// SPDX-License-Identifier: AGPL-3.0-or-later
#pragma once
#include <algorithm>
#include <cmath>
#include <cstdio>

namespace acid {
constexpr const char* filters[]={"TeeBee","Diode","MS-20","Juno 106","Wasp","A-124","SEM","ARP 4075"};
constexpr const char* squares[]={"Classic","Circuit"};
constexpr const char* waves[]={"Triangle","Ramp up","Ramp down","Square","S & H","Pink"};
constexpr const char* destinations[]={"Cutoff","Volume","Pitch","Pulse width","Resonance","Filter FM","Env mod","Decay","Accent","Waveform","Morph"};
constexpr int destinationsDSP[]={0,1,2,3,4,6,7,8,9,10,13};
constexpr const char* syncs[]={"Free","Key sync"};
struct Spec {
    const char* name;
    double lo,hi,initial;
    const char* fmt;
    bool exponential=false;
    const char* const* choices=nullptr;
    int steps=0;
    double plain(double v) const {
        v=std::clamp(v,0.,1.);
        const auto x=exponential ? lo*std::pow(hi/lo,v) : lo+(hi-lo)*v;
        return steps ? std::round(x) : x;
    }
    double norm(double x) const {
        x=std::clamp(x,lo,hi);
        if(steps) x=std::round(x);
        return exponential ? std::log(x/lo)/std::log(hi/lo) : (x-lo)/(hi-lo);
    }
    void format(double v,char* out) const {
        double x=plain(v);
        if(choices) std::snprintf(out,64,"%s",choices[int(x)]);
        else std::snprintf(out,64,fmt,x);
    }
};
constexpr Spec params[]={
    {"WAVE",0,100,0,"%.0f%% SQ"},
    {"TUNING",-700,700,0,"%+.0f ct"},
    {"CUTOFF",40,2394,820,"%.0f Hz",true},
    {"RESONANCE",0,100,55,"%.1f%%"},
    {"ENV MOD",0,100,65,"%.1f%%"},
    {"DECAY",30,3000,505,"%.0f ms",true},
    {"ACCENT",0,100,70,"%.1f%%"},
    {"VOLUME",-60,0,-15,"%.1f dB"},
    {"ATTACK",0.3,3000,3,"%.1f ms",true},
    {"SLIDE",2,360,60,"%.0f ms"},
    {"AMP DEC",30,3000,1230,"%.0f ms"},
    {"ACC DEC",30,3000,200,"%.0f ms"},
    {"ACC SWEEP",15,2000,15,"%.0f ms",true},
    {"SUB LEVEL",0,100,0,"%.1f%%"},
    {"SUB BLEND",0,100,0,"%.1f%%"},
    {"REVERSE",0,100,0,"%.1f%%"},
    {"FILTER",0,7,0,"",false,filters,7},
    {"MORPH",0,100,0,"%.1f%%"},
    {"DRIVE",0,16,0,"+%.1f dB"},
    {"FILTER FM",0,100,0,"%.1f%%"},
    {"BASS COMP",0,100,0,"%.1f%%"},
    {"RES TRIM",85,115,100,"%.1f%%"},
    {"FB HPF",100,350,150,"%.0f Hz",true},
    {"SQUARE",0,1,0,"",false,squares,1},
    {"LFO WAVE",0,5,0,"",false,waves,5},
    {"RATE",.1,20,2,"%.2f Hz",true},
    {"DEST",0,10,0,"",false,destinations,10},
    {"DEPTH",0,100,0,"%.1f%%"},
    {"PHASE",0,360,0,"%.0f deg"},
    {"RETRIG",0,1,0,"",false,syncs,1},
    {"CONTOUR",-100,100,0,"%+.1f%%"},
    {"ACC THRESH",1,127,100,"%.0f vel",false,nullptr,126},
};
constexpr unsigned count=sizeof(params)/sizeof(params[0]);
static_assert(count==32);
}
