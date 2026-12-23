// SPDX-License-Identifier: AGPL-3.0-or-later
// A single-component VST3 for Maschine+. The audio thread owns all DSP state.
#include "pluginterfaces/base/ibstream.h"
#include "pluginterfaces/vst/ivstaudioprocessor.h"
#include "pluginterfaces/vst/ivsteditcontroller.h"
#include "pluginterfaces/vst/ivstevents.h"
#include "pluginterfaces/vst/ivstparameterchanges.h"
#include "pluginterfaces/vst/ivstprocesscontext.h"
#include "params.h"
#include "rosic_Open303.h"
#include <atomic>
#include <cstring>
#include <cstdlib>
#include <memory>
#include <new>
#if defined(__SSE2__)
#include <xmmintrin.h>
#endif

namespace acid {
using namespace Steinberg;
using namespace Steinberg::Vst;
constexpr TUID cid=INLINE_UID(0x88F5E3C7,0x3640434B,0xBEC12B76,0x2727C3C7);
constexpr char name[]="JC-303";
constexpr char vendor[]="JC-303";
constexpr char version[]="0.1.1";
static_assert(std::atomic<double>::is_always_lock_free);
static bool eq(const char* x,const char* y){return x && !std::memcmp(x,y,16);}
static void ascii(TChar* dst,const char* src){
    int i=0;
    while(src[i] && i<127){dst[i]=static_cast<unsigned char>(src[i]); ++i;}
    dst[i]=0;
}
struct NoDenormals {
#if defined(__SSE2__)
    unsigned saved=_mm_getcsr();
    NoDenormals(){_mm_setcsr(saved|0x8040);}
    ~NoDenormals(){_mm_setcsr(saved);}
#endif
};

class Synth final : public IComponent, public IAudioProcessor, public IEditController {
    std::atomic<uint32> refs{1};
    std::atomic<double> values[count]{};
    double applied[count]{};
    rosic::Open303 engine;
    int threshold=100;
    int32 held[128]{};
    bool down[128]{};
    void stop(){
        engine.allNotesOff();
        std::fill_n(down,128,false);
    }
    void apply(){
        for(unsigned i=0;i<count;++i){
            const double v=values[i].load(std::memory_order_relaxed);
            if(applied[i]==v) continue;
            applied[i]=v;
            const double x=params[i].plain(v);
            switch(i){
            case 0:engine.setWaveform(v);break;
            case 1:engine.setTuning(440.*std::exp2(x/1200.));break;
            case 2:engine.setCutoff(x);break;
            case 3:engine.setResonance(x);break;
            case 4:engine.setEnvMod(x);break;
            case 5:engine.setDecay(x);break;
            case 6:engine.setAccent(x);break;
            case 7:engine.setVolume(x);break;
            case 8:engine.setNormalAttack(x);break;
            case 9:engine.setSlideTime(x);break;
            case 10:engine.setAmpDecay(x);break;
            case 11:engine.setAccentDecay(x);break;
            case 12:engine.setAccentSweep(x);break;
            case 13:engine.setSubOscGain(v);break;
            case 14:engine.setSubOscBlend(v);break;
            case 15:engine.setReverseGate(v);break;
            case 16:engine.setFilterType(static_cast<dfl::FilterType>(int(x)));break;
            case 17:engine.setFilterMode(v);break;
            case 18:engine.setFilterDrive(x);break;
            case 19:engine.setFilterFmDepth(v);break;
            case 20:engine.setPassbandCompensation(v);break;
            case 21:engine.setResonanceTrim(x*.01);break;
            case 22:engine.setFeedbackHighpass(x);break;
            case 23:engine.setSquareModel(static_cast<rosic::SquareModel>(int(x)));engine.setCircuitPulseShape(x>0);break;
            case 24:engine.setLfoWaveform(int(x));break;
            case 25:engine.setLfoRate(x);break;
            case 26:engine.setLfoDestination(destinationsDSP[int(x)]);break;
            case 27:engine.setLfoDepth(v);engine.setLfoOn(v>0);break;
            case 28:engine.setLfoPhase(v);break;
            case 29:engine.setLfoKeySync(x>0);break;
            case 30:engine.setLfoContour(x*.01);break;
            case 31:threshold=int(x);break;
            }
        }
    }
    void note(const Event& e){
        bool on=e.type==Event::kNoteOnEvent;
        if(!on && e.type!=Event::kNoteOffEvent) return;
        int pitch=on?e.noteOn.pitch:e.noteOff.pitch;
        int32 id=on?e.noteOn.noteId:e.noteOff.noteId;
        if(pitch<0 || pitch>127 || e.busIndex!=0) return;
        if(on && e.noteOn.velocity>0 && std::isfinite(e.noteOn.velocity)){
            int v=std::max(1,int(std::lround(127*std::min(e.noteOn.velocity,1.f))));
            if(down[pitch]) engine.noteOn(pitch,0,0);
            held[pitch]=id;
            down[pitch]=true;
            engine.noteOn(pitch,v>=threshold?std::max(v,100):std::min(v,99),0);
        } else if(down[pitch] && (id<0 || held[pitch]<0 || id==held[pitch])){
            down[pitch]=false;
            engine.noteOn(pitch,0,0);
        }
    }
public:
    Synth(){
        for(unsigned i=0;i<count;i++) values[i]=params[i].norm(params[i].initial);
        std::fill_n(applied,count,-1.);
    }
    tresult queryInterface(const TUID id,void** obj) override {
        if(!obj) return kInvalidArgument;
        *obj=nullptr;
        if(eq(id,FUnknown_iid)||eq(id,IPluginBase_iid)||eq(id,IComponent_iid)) *obj=static_cast<IComponent*>(this);
        else if(eq(id,IAudioProcessor_iid)) *obj=static_cast<IAudioProcessor*>(this);
        else if(eq(id,IEditController_iid)) *obj=static_cast<IEditController*>(this);
        else return kNoInterface;
        addRef();
        return kResultOk;
    }
    uint32 addRef() override {return ++refs;}
    uint32 release() override {auto n=--refs;if(!n) delete this;return n;}
    tresult initialize(FUnknown*) override {return kResultOk;}
    tresult terminate() override {return kResultOk;}
    tresult getControllerClassId(TUID) override {return kNotImplemented;}
    tresult setIoMode(IoMode) override {return kResultOk;}
    int32 getBusCount(MediaType t,BusDirection d) override {
        return (t==kAudio && d==kOutput)||(t==kEvent && d==kInput);
    }
    tresult getBusInfo(MediaType t,BusDirection d,int32 i,BusInfo& b) override {
        if(i || !getBusCount(t,d))return kInvalidArgument;
        b={};b.mediaType=t;b.direction=d;b.channelCount=t==kAudio?2:1;
        b.busType=kMain;b.flags=BusInfo::kDefaultActive;
        ascii(b.name,t==kAudio?"Stereo Out":"Event In");return kResultOk;
    }
    tresult getRoutingInfo(RoutingInfo&,RoutingInfo&) override {return kNotImplemented;}
    tresult activateBus(MediaType t,BusDirection d,int32 i,TBool) override {
        return !i && getBusCount(t,d)?kResultOk:kInvalidArgument;
    }
    tresult setActive(TBool on) override {if(!on)stop();return kResultOk;}
    tresult setBusArrangements(SpeakerArrangement*,int32 ni,SpeakerArrangement* a,int32 no) override {
        return !ni && no==1 && a && *a==SpeakerArr::kStereo?kResultTrue:kResultFalse;
    }
    tresult getBusArrangement(BusDirection d,int32 i,SpeakerArrangement& a) override {
        if(i || d!=kOutput)return kInvalidArgument;
        a=SpeakerArr::kStereo;return kResultOk;
    }
    tresult canProcessSampleSize(int32 s) override {return s==kSample32?kResultTrue:kResultFalse;}
    uint32 getLatencySamples() override {return 0;}
    uint32 getTailSamples() override {return kInfiniteTail;}
    tresult setupProcessing(ProcessSetup& s) override {
        if(s.symbolicSampleSize!=kSample32 || !(s.sampleRate>=22050 && s.sampleRate<=192000))return kResultFalse;
        engine.setSampleRate(s.sampleRate);
        std::fill_n(applied,count,-1.);
        apply();return kResultOk;
    }
    tresult setProcessing(TBool on) override {if(!on)stop();return kResultOk;}
    tresult process(ProcessData& d) override {
        NoDenormals guard;
        if(auto changes=d.inputParameterChanges){
            for(int i=0;i<changes->getParameterCount();++i){
                auto q=changes->getParameterData(i);
                if(!q || q->getPointCount()<1)continue;
                int32 t;double v;
                if(q->getPoint(q->getPointCount()-1,t,v)==kResultOk)setParamNormalized(q->getParameterId(),v);
            }
        }
        apply();
        if(d.processContext && (d.processContext->state & ProcessContext::kTempoValid))
            engine.setReverseTempo(d.processContext->tempo);
        if(d.numSamples<=0 || d.numOutputs<1 || !d.outputs)return kResultOk;
        auto& b=d.outputs[0];
        if(d.symbolicSampleSize!=kSample32 || b.numChannels!=2 || !b.channelBuffers32)return kResultFalse;
        auto left=b.channelBuffers32[0],right=b.channelBuffers32[1];
        if(!left || !right)return kResultFalse;
        int pos=0;
        bool silent=true;
        auto render=[&](int end){
            double block[64];
            while(pos<end){
                int n=std::min(64,end-pos);
                engine.renderBlock(block,n);
                for(int j=0;j<n;++j,++pos){
                    double raw=std::isfinite(block[j])?block[j]:0.;
                    if(std::abs(raw)>.90) raw=std::copysign(.90+.10*std::tanh(10*(std::abs(raw)-.90)),raw);
                    float y=float(raw);
                    left[pos]=right[pos]=y;
                    if(y!=0)silent=false;
                }
            }
        };
        if(auto list=d.inputEvents){
            for(int i=0;i<list->getEventCount();i++){
                Event e{};
                if(list->getEvent(i,e)!=kResultOk)continue;
                render(std::clamp(e.sampleOffset,pos,d.numSamples));
                note(e);
            }
        }
        render(d.numSamples);b.silenceFlags=silent?3:0;return kResultOk;
    }
    int32 getParameterCount() override {return count;}
    tresult getParameterInfo(int32 i,ParameterInfo& p) override {
        if(i<0 || unsigned(i)>=count)return kInvalidArgument;
        const auto& s=params[i];
        p={};p.id=i;p.stepCount=s.steps;p.defaultNormalizedValue=s.norm(s.initial);
        p.flags=ParameterInfo::kCanAutomate|(s.choices?ParameterInfo::kIsList:0);
        ascii(p.title,s.name);ascii(p.shortTitle,s.name);return kResultOk;
    }
    tresult getParamStringByValue(ParamID i,double v,String128 out) override {
        if(i>=count || !std::isfinite(v) || !out)return kInvalidArgument;
        char s[64];params[i].format(v,s);ascii(out,s);return kResultOk;
    }
    tresult getParamValueByString(ParamID i,TChar* in,double& v) override {
        if(i>=count || !in)return kInvalidArgument;
        char s[129]{};for(int n=0;n<128 && in[n];n++)s[n]=char(in[n]);
        auto& p=params[i];
        if(p.choices){
            for(int n=0;n<=p.steps;n++)if(!std::strcmp(s,p.choices[n])){v=p.norm(n);return kResultOk;}
            return kResultFalse;
        }
        char* end=nullptr;double x=std::strtod(s,&end);
        if(s==end || !std::isfinite(x))return kResultFalse;
        v=p.norm(x);return kResultOk;
    }
    double normalizedParamToPlain(ParamID i,double v) override {return i<count?params[i].plain(v):0;}
    double plainParamToNormalized(ParamID i,double v) override {return i<count?params[i].norm(v):0;}
    double getParamNormalized(ParamID i) override {return i<count?values[i].load():0;}
    tresult setParamNormalized(ParamID i,double v) override {
        if(i>=count || !std::isfinite(v))return kInvalidArgument;
        values[i]=params[i].steps?params[i].norm(params[i].plain(v)):std::clamp(v,0.,1.);
        return kResultOk;
    }
    tresult setComponentHandler(IComponentHandler*) override {return kResultOk;}
    IPlugView* createView(FIDString) override {return nullptr;}
    struct Preset {uint32 magic=0x3330434a,version=2; double v[count];};
    tresult getState(IBStream* s) override {
        Preset p;for(unsigned i=0;i<count;i++)p.v[i]=values[i];
        int32 n=0;return s && s->write(&p,sizeof p,&n)==kResultOk && n==sizeof p?kResultOk:kResultFalse;
    }
    tresult setState(IBStream* s) override {
        Preset p;int32 n=0;
        if(!s || s->read(&p,sizeof p,&n)!=kResultOk || n!=sizeof p || p.magic!=0x3330434a || (p.version!=1 && p.version!=2))return kResultFalse;
        for(double v:p.v)if(!(v>=0 && v<=1))return kResultFalse;
        // Preserve the saved cutoff in Hz across the 0.1.0 range change.
        if(p.version==1) p.v[2]=params[2].norm(314.*std::pow(2394./314.,p.v[2]));
        for(unsigned i=0;i<count;i++)setParamNormalized(i,p.v[i]);
        return kResultOk;
    }
    tresult setComponentState(IBStream* s) override {return setState(s);}
};

class Factory final : public IPluginFactory2 {
    std::atomic<uint32> refs{1};
public:
    tresult queryInterface(const TUID id,void** obj) override {
        if(!obj)return kInvalidArgument;
        *obj=nullptr;
        if(!eq(id,FUnknown_iid)&&!eq(id,IPluginFactory_iid)&&!eq(id,IPluginFactory2_iid))return kNoInterface;
        *obj=static_cast<IPluginFactory2*>(this);addRef();return kResultOk;
    }
    uint32 addRef() override {return ++refs;}
    uint32 release() override {return --refs;}
    tresult getFactoryInfo(PFactoryInfo* f) override {
        if(!f)return kInvalidArgument;
        *f=PFactoryInfo(vendor,"","",PFactoryInfo::kUnicode);return kResultOk;
    }
    int32 countClasses() override {return 1;}
    tresult getClassInfo(int32 i,PClassInfo* out) override {
        if(i || !out)return kInvalidArgument;
        *out=PClassInfo(cid,PClassInfo::kManyInstances,kVstAudioEffectClass,name);return kResultOk;
    }
    tresult getClassInfo2(int32 i,PClassInfo2* out) override {
        if(i || !out)return kInvalidArgument;
        *out=PClassInfo2(cid,PClassInfo::kManyInstances,kVstAudioEffectClass,name,0,"Instrument|Synth",vendor,version,kVstVersionString);
        return kResultOk;
    }
    tresult createInstance(FIDString id,FIDString iid,void** obj) override {
        if(!obj)return kInvalidArgument;
        *obj=nullptr;
        if(!eq(id,cid))return kNoInterface;
        try{
            auto* p=new Synth;
            auto r=p->queryInterface(iid,obj);
            p->release();return r;
        }catch(...){return kOutOfMemory;}
    }
};
}
#define ENTRY extern "C" __attribute__((visibility("default")))
ENTRY bool ModuleEntry(void*){return true;}
ENTRY bool ModuleExit(){return true;}
ENTRY Steinberg::IPluginFactory* GetPluginFactory(){
    static acid::Factory factory;
    factory.addRef();return &factory;
}
