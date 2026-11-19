#!/usr/bin/env python3
"""Exercise live joystick capture before Vita autosave, serialization and reload."""
from pathlib import Path
import re, subprocess, tempfile
root = Path(__file__).resolve().parents[1]

def function(source, name):
    match = re.search(r"^[^\n{};]*\b" + name + r"\([^)]*\)\s*\n\{", source, re.M)
    assert match, name
    start = source.index("{", match.start())
    depth = 0
    for i in range(start, len(source)):
        if source[i] == "{": depth += 1
        if source[i] == "}":
            depth -= 1
            if depth == 0: return source[match.start():i+1]
    raise AssertionError(name)

joy = (root / "src/m_joy.cpp").read_text()
sdl = (root / "src/posix/sdl/i_joystick.cpp").read_text()
misc = (root / "src/m_misc.cpp").read_text()
fixture = r"""
#include <cassert>
#include <cmath>
#include <cstdio>
#include <cstring>
#include <cerrno>
#include <cstdlib>
#include <map>
#include <string>
#include <vector>
#define mysnprintf snprintf
#define countof(x) (sizeof(x)/sizeof((x)[0]))
struct FString : std::string {
 using std::string::string;
 bool IsEmpty() const {return empty();}
};
enum EJoyAxis {JOYAXIS_None, JOYAXIS_Yaw, JOYAXIS_Pitch, JOYAXIS_Forward, JOYAXIS_Side, NUM_JOYAXIS};
struct IJoystickConfig {
 int id; float sensitivity=1; float dead[2]={.18f,.18f}, scale[2]={1,1};
 EJoyAxis mapping[2]={JOYAXIS_Yaw,JOYAXIS_Forward};
 explicit IJoystickConfig(int i):id(i){}
 std::string GetIdentifier(){return "JS:"+std::to_string(id);}
 int GetNumAxes(){return 2;}
 void SetDefaultConfig(){sensitivity=1;for(int i=0;i<2;i++){dead[i]=.18f;scale[i]=1;}mapping[0]=JOYAXIS_Yaw;mapping[1]=JOYAXIS_Forward;}
 float GetSensitivity(){return sensitivity;} void SetSensitivity(float x){sensitivity=x;}
 bool IsSensitivityDefault(){return sensitivity==1;}
 float GetAxisDeadZone(int i){return dead[i];} void SetAxisDeadZone(int i,float x){dead[i]=x;}
 bool IsAxisDeadZoneDefault(int i){return dead[i]==.18f;}
 float GetAxisScale(int i){return scale[i];} void SetAxisScale(int i,float x){scale[i]=x;}
 bool IsAxisScaleDefault(int i){return scale[i]==1;}
 EJoyAxis GetAxisMap(int i){return mapping[i];} void SetAxisMap(int i,EJoyAxis x){mapping[i]=x;}
 bool IsAxisMapDefault(int i){return mapping[i]==(i?JOYAXIS_Forward:JOYAXIS_Yaw);}
};
struct Config {
 using Sections=std::map<std::string,std::map<std::string,std::string>>;
 Sections sections; std::string current;
 bool SetSection(const std::string& name,bool create){if(!create&&!sections.count(name))return false;current=name;if(create)sections[name];return true;}
 void ClearCurrentSection(){sections[current].clear();}
 void SetValueForKey(const char*k,const char*v){sections[current][k]=v;}
 const char* GetValueForKey(const char*k){auto&s=sections.at(current);auto i=s.find(k);return i==s.end()?nullptr:i->second.c_str();}
 bool SectionIsEmpty(){return sections[current].empty();}
 void DeleteCurrentSection(){sections.erase(current);}
} *GameConfig=nullptr;
template<class T> struct Array : std::vector<T>{unsigned Size() const{return this->size();}};
struct SDLInputJoystickManager {
 Array<IJoystickConfig*> Joysticks;
 void SaveConfigs() const;
};
SDLInputJoystickManager *JoystickManager=nullptr;
unsigned now=1000;unsigned I_MSTime(){return now;}
enum {GS_STARTUP,GS_LEVEL};int gamestate=GS_LEVEL;
struct {FString ConfigName="Doom";} gameinfo;
unsigned writes=0;Config::Sections disk;
bool M_SaveDefaults(const char*){++writes;disk=GameConfig->sections;return true;}
#define Printf printf
"""
code = fixture + "\n"
for name in ["M_SetJoystickConfigSection", "M_LoadJoystickConfig", "M_SaveJoystickConfig"]:
    code += function(joy, name) + "\n"
match = re.search(r"\tvoid SaveConfigs\(\) const\s*\n\t\{.*?\n\t\}", sdl, re.S)
assert match
code += match.group(0).replace("void SaveConfigs()", "void SDLInputJoystickManager::SaveConfigs()") + "\n"
code += function(sdl, "I_SaveJoystickConfigs") + "\n"
code += function(misc, "M_VitaSaveConfig") + "\n"
code += r"""
int main(){
 Config config;GameConfig=&config;SDLInputJoystickManager manager;JoystickManager=&manager;
 IJoystickConfig first(0),second(1);manager.Joysticks.push_back(&first);manager.Joysticks.push_back(&second);
 first.sensitivity=2.5f;first.dead[0]=.27f;first.scale[1]=-1.5f;first.mapping[0]=JOYAXIS_Side;
 second.sensitivity=.75f;
 gamestate=GS_STARTUP;M_VitaSaveConfig(true);assert(writes==0);
 gamestate=GS_LEVEL;gameinfo.ConfigName="";M_VitaSaveConfig(true);assert(writes==0);
 gameinfo.ConfigName="Doom";M_VitaSaveConfig(false);assert(writes==1);
 assert(disk.at("Joy:JS:0").at("Sensitivity")=="2.5");
 assert(disk.at("Joy:JS:1").at("Sensitivity")=="0.75");
 IJoystickConfig restored(0);Config restart;restart.sections=disk;GameConfig=&restart;
 assert(M_LoadJoystickConfig(&restored));
 assert(restored.sensitivity==2.5f&&std::abs(restored.dead[0]-.27f)<.00001f);
 assert(restored.scale[1]==-1.5f&&restored.mapping[0]==JOYAXIS_Side);
 GameConfig=&config;first.sensitivity=3;now=5000;M_VitaSaveConfig(false);
 assert(writes==1&&disk.at("Joy:JS:0").at("Sensitivity")=="2.5");
 M_VitaSaveConfig(true);assert(writes==2&&disk.at("Joy:JS:0").at("Sensitivity")=="3");
 first.SetDefaultConfig();now=15000;M_VitaSaveConfig(false);
 assert(writes==3&&!disk.count("Joy:JS:0")&&disk.count("Joy:JS:1"));
 GameConfig=&restart;restart.sections=disk;
 assert(!M_LoadJoystickConfig(&restored)&&restored.sensitivity==1&&restored.scale[1]==1);
 assert(restored.mapping[0]==JOYAXIS_Yaw&&restored.dead[0]==.18f);
 GameConfig=nullptr;I_SaveJoystickConfigs();M_VitaSaveConfig(true);assert(writes==3);
 JoystickManager=nullptr;GameConfig=&config;I_SaveJoystickConfigs();
 puts("PASS: live joystick capture, two controllers, saved-value reload, defaults cleanup, autosave throttle, forced saves and startup/null guards");
}
"""
with tempfile.TemporaryDirectory(prefix="vita-joy-save-") as d:
    p = Path(d); (p / "test.cpp").write_text(code)
    subprocess.run(["g++","-std=c++17","-fsanitize=address,undefined","-fno-omit-frame-pointer",str(p/"test.cpp"),"-o",str(p/"test")],check=True)
    subprocess.run([str(p/"test")],check=True)
