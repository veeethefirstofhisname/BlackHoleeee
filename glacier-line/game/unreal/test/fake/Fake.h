// Not a part of Unreal: what the test program and the stand-ins themselves need. The sources of the project never include it
#pragma once
#include "CoreMinimal.h"
#include <functional>
#include <string>
#include <vector>
// like check and checkf, but also in the finished game: the stand-ins always look
#define must(expr) { if (!(expr)) { FDebug::FakeFailed("Unreal would stop here", #expr, __FILE__, __LINE__, true); } }
#define mustf(expr, format, ...) { if (!(expr)) { FDebug::FakeFailedf("Unreal would stop here", #expr, __FILE__, __LINE__, true, format, ##__VA_ARGS__); } }
namespace fake {
CORE_API std::string Narrow(const TCHAR* t); CORE_API std::string Narrow(const FString& s); CORE_API FString Wide(const std::string& s);
CORE_API void Say(const char* Kind, const std::string& Text);
CORE_API void Wrong(const std::string& Text);          // a mistake: the test program ends with an error when there was one
CORE_API void Hint(const std::string& Text);           // works, but look at it
struct Counters { int Errors = 0, Warnings = 0, Checks = 0, Ensures = 0, Wrong = 0, Hints = 0; }; CORE_API Counters& Count();
CORE_API std::function<void(const std::string& Category, const std::string& Text, int Verbosity)>& Listener();          // hears every line of the log and prints it, if it wants
struct Places { std::string Project, Saved, Engine = "/nowhere/UnrealEngine/", Name = "GlacierLine", Clipboard; bool bCommandlet = false; std::vector<std::string> Variables; }; CORE_API Places& Where();          // folders end with /
struct Clock { double Now = 0, Delta = 1. / 60.; bool bFocus = true; }; CORE_API Clock& Time();
CORE_API void ShutdownModules(); CORE_API std::function<bool(const std::string& File)>& AlsoThere();          // a file that is not on the disk, but would be in Unreal (*.uasset)
}
