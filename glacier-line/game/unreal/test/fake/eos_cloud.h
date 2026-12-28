// Not a part of the EOS SDK: how a test leads the small service of fake_eos.cpp. Its clock only goes on with Tick, so every run is the same
#pragma once
#include <cstdint>
#include <string>
#include "Fake.h"
namespace fake {
/// Answer: seconds until the service answers; Trip: seconds of a packet from computer to computer; Loss: of the quick ones. Computer: number of the next one that signs in, grows by itself. Offline: number of the computer without internet, 0 none; bDead: the service never answers; bRefuses: the numbers of the owner are wrong
struct Cloud { double Answer = .15, Trip = .06, Loss = .02, Slow = 0; int Computer = 1, Offline = 0; bool bDead = false, bRefuses = false; std::string Taken; int Packets = 0, Lost = 0, Biggest = 0, Calls = 0; };
ENGINE_API Cloud& Eos();
ENGINE_API void EosTick(double Seconds);               // the clock, and the tick of every computer that the plug-in keeps going
ENGINE_API void EosExpire();                           // every computer hears that its entry ends soon
ENGINE_API void EosForget();                           // the entry of every computer has run out, and nobody hears of it (they slept)
ENGINE_API void EosCloseLobbies();                     // the service forgets every lobby
ENGINE_API int EosLobbies();                           // how many there are
ENGINE_API void EosEnd();                              // nothing may be left: complains otherwise
}
