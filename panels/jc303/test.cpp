// SPDX-License-Identifier: AGPL-3.0-or-later
#include "plugin.cpp"
#undef NDEBUG
#include <cassert>
#include <vector>
#include <fstream>
using namespace Steinberg;
using namespace Steinberg::Vst;
#define MOCK_REF uint32 addRef() override{return 1;} uint32 release() override{return 1;} \
tresult queryInterface(const TUID,void**) override{return kNoInterface;}
struct Events : IEventList {
    MOCK_REF
    std::vector<Event> notes;
    int32 getEventCount()override{return int32(notes.size());}
    tresult getEvent(int32 i,Event& e) override {e=notes.at(i);return kResultOk;}
    tresult addEvent(Event& e) override {notes.push_back(e);return kResultOk;}
    void push(int off,int key,int vel){
        Event e{};e.sampleOffset=off;
        if(vel){e.type=Event::kNoteOnEvent;e.noteOn.pitch=key;e.noteOn.noteId=key;e.noteOn.velocity=vel/127.f;}
        else{e.type=Event::kNoteOffEvent;e.noteOff.pitch=key;e.noteOff.noteId=key;}
        notes.push_back(e);
    }
};
struct State : IBStream {
    MOCK_REF
    std::vector<char> bytes;
    tresult write(void* p,int32 n,int32* done)override{
        bytes.assign((char*)p,(char*)p+n);*done=n;return kResultOk;
    }
    tresult read(void* p,int32 n,int32* done)override{
        *done=std::min(n,int32(bytes.size()));memcpy(p,bytes.data(),*done);return kResultOk;
    }
    tresult seek(int64,int32,int64*)override{return kNotImplemented;}
    tresult tell(int64*)override{return kNotImplemented;}
};
int main(){
    auto factory=GetPluginFactory();
    PFactoryInfo maker{};
    assert(factory->getFactoryInfo(&maker)==kResultOk && !std::strcmp(maker.vendor,"JC-303"));
    PClassInfo2 detail{};
    assert(static_cast<IPluginFactory2*>(factory)->getClassInfo2(0,&detail)==kResultOk && !std::strcmp(detail.vendor,"JC-303"));
    PClassInfo info{};
    assert(factory->getClassInfo(0,&info)==kResultOk);
    void* ptr=nullptr;
    assert(factory->createInstance(info.cid,IComponent_iid,&ptr)==kResultOk);
    auto c=static_cast<IComponent*>(ptr);
    assert(c->initialize(nullptr)==kResultOk);
    assert(c->queryInterface(IAudioProcessor_iid,&ptr)==kResultOk);
    auto proc=static_cast<IAudioProcessor*>(ptr);
    assert(c->queryInterface(IEditController_iid,&ptr)==kResultOk);
    auto ctrl=static_cast<IEditController*>(ptr);
    assert(ctrl->getParameterCount()==32);
    State state;
    assert(c->getState(&state)==kResultOk);
    assert(ctrl->normalizedParamToPlain(2,0.)==40.);
    assert(std::abs(ctrl->normalizedParamToPlain(2,1.)-2394.)<1e-6);
    for(double value : {0.,.25,.5,.75,1.}){
        State old=state;
        uint32 version=1;
        std::memcpy(old.bytes.data()+4,&version,sizeof version);
        std::memcpy(old.bytes.data()+8+2*sizeof(double),&value,sizeof value);
        assert(c->setState(&old)==kResultOk);
        double hz=ctrl->normalizedParamToPlain(2,ctrl->getParamNormalized(2));
        assert(std::abs(hz-314.*std::pow(2394./314.,value))<1e-6);
    }
    assert(c->setState(&state)==kResultOk);
    for(int i=0;i<32;++i){
        ParameterInfo p{};
        assert(ctrl->getParameterInfo(i,p)==kResultOk && p.id==i);
        String128 text{};
        assert(ctrl->getParamStringByValue(i,p.defaultNormalizedValue,text)==kResultOk);
        double v=0;
        assert(ctrl->getParamValueByString(i,text,v)==kResultOk);
        assert(std::abs(v-p.defaultNormalizedValue)<0.002);
        ctrl->setParamNormalized(i,1.);
    }
    assert(c->setState(&state)==kResultOk);
    assert(ctrl->getParamNormalized(16)==0);
    state.bytes.pop_back();
    assert(c->setState(&state)!=kResultOk);
    assert(ctrl->setParamNormalized(0,NAN)!=kResultOk);
    float l[256],r[256];
    float* buffers[]={l,r};
    AudioBusBuffers out{};out.channelBuffers32=buffers;out.numChannels=2;
    Events events;
    ProcessData d{};d.numOutputs=1;d.outputs=&out;d.inputEvents=&events;d.symbolicSampleSize=kSample32;
    auto render=[&](int n){
        d.numSamples=n;
        assert(proc->process(d)==kResultOk);
        events.notes.clear();
        double energy=0;
        for(int i=0;i<n;++i){
            assert(std::isfinite(l[i])&&l[i]==r[i]&&std::abs(l[i])<=1.);
            energy+=l[i]*l[i];
        }
        return energy;
    };
    for(int rate:{44100,48000,96000}){
        ProcessSetup setup{kRealtime,kSample32,256,double(rate)};
        assert(proc->setupProcessing(setup)==kResultOk);
        c->setActive(true);proc->setProcessing(true);
        events.push(37,36,110);
        render(256);
        if(rate==44100)for(int i=0;i<37;++i)assert(l[i]==0);
        events.push(0,43,78);events.push(2,36,0);
        for(int f=0;f<8;f++){
            ctrl->setParamNormalized(16,f/7.);
            double sum=0;
            for(int i=0;i<60;++i){
                if(i==2){events.push(0,43,0);events.push(1,43,110);}
                ctrl->setParamNormalized(2,i/60.);
                sum+=render(128);
            }
            assert(sum>.0001);
        }
        events.push(0,43,0);
        double last=0;
        for(int i=0;i<rate*4/256;++i)last=render(256);
        assert(last<1e-5);
        proc->setProcessing(false);c->setActive(false);
        std::printf("%d Hz, all filters, release OK\n",rate);
    }
    // Check both the internal cutoff and the audio response below 200 Hz.
    for(int f : {0,1}){
        double previous=0.;
        for(double hz : {40.,80.,160.,314.}){
            auto voice=std::make_unique<rosic::Open303>();
            voice->setSampleRate(48000);
            voice->setFilterType(static_cast<dfl::FilterType>(f));
            voice->setCutoff(hz);
            voice->setResonance(0);
            voice->setEnvMod(0);
            voice->setVolume(-15);
            voice->noteOn(36,80,0);
            double sum=0;
            double block[64];
            for(int i=0;i<375;++i){
                voice->renderBlock(block,64);
                for(double y:block){
                    assert(std::isfinite(y));
                    if(i>=225) sum+=y*y;
                }
            }
            double actual=voice->getFilterCutoff();
            std::printf("filter %d, knob %.0f Hz, final %.1f Hz, %.2f dBFS RMS\n",f,hz,actual,10.*std::log10(sum/9600));
            assert(actual>=20. && actual<1.5*hz && (hz>=200. || actual<200.));
            assert(sum>0. && sum>previous*1.01);
            previous=sum;
        }
    }
    State original;
    original.bytes=state.bytes;
    original.bytes.push_back(0);
    assert(c->setState(&original)==kResultOk);
    ProcessSetup setup{kRealtime,kSample32,256,48000};
    proc->setupProcessing(setup);c->setActive(true);proc->setProcessing(true);
    int keys[]={36,36,48,39,34,41,43,36,36,48,46,43,39,34,31,34};
    std::ofstream file("state/demo.f32",std::ios::binary);
    for(int step=0;step<64;step++){
        int i=step%16;
        int key=keys[i];
        bool tie=i==1||i==5||i==8||i==13;
        events.push(0,key,i%4==0||i==6||i==11?116:75);
        ctrl->setParamNormalized(0,step>=32?1.:0.);
        ctrl->setParamNormalized(2,.48-.37*std::cos(step*.20));
        ctrl->setParamNormalized(3,.72);
        for(int j=0;j<6000;j+=120){
            if(j==120 && i && (i==2||i==6||i==9||i==14))events.push(0,keys[i-1],0);
            if(j==3000&&!tie)events.push(0,key,0);
            render(120);file.write((char*)l,120*sizeof(float));
        }
    }
    for(int i=0;i<200;++i){render(120);file.write((char*)l,120*sizeof(float));}
    proc->setProcessing(false);c->setActive(false);c->terminate();
    proc->release();ctrl->release();c->release();factory->release();
    std::puts("Events, parameter text, state round trip and demo OK");
}
