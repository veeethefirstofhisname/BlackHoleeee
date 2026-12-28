// The rules of the game (../core) and the few steps between the two worlds: axes, texts, files, names of assets.
// The only file that includes the headers of core/ (DESIGN.md, section 7): some of their names are macros of Windows, others could meet macros of the engine. Whoever needs the rules includes this one, as the last of the includes.
#pragma once

#include "CoreMinimal.h"

THIRD_PARTY_INCLUDES_START
#pragma push_macro("IN")
#pragma push_macro("OUT")
#pragma push_macro("PI")
#pragma push_macro("TEXT")
#pragma push_macro("check")
#pragma push_macro("interface")
#pragma push_macro("max")
#pragma push_macro("min")
#pragma push_macro("verify")
#undef IN
#undef OUT
#undef PI
#undef TEXT
#undef check
#undef interface
#undef max
#undef min
#undef verify
// These three do not come back: the rules have members with such names (gl::Heard::near), and the files that read them would stumble over the macros.
// Windows itself writes NEAR and FAR, which stand for the small ones there; they become empty at once
#undef near
#undef far
#undef small
#ifdef FAR
#undef FAR
#undef NEAR
#define FAR
#define NEAR
#endif
#if defined(_MSC_VER)
#pragma warning(push)
// numbers that become smaller types, names that cover other names, parts that are never reached: all wanted in the rules, which are tested outside
#pragma warning(disable : 4018 4100 4127 4146 4189 4244 4245 4267 4305 4334 4389 4456 4457 4458 4459 4505 4701 4702 4703 4706 4800 4804 4805 4806 4996)
#endif

// what the rules take from the standard library
#include <algorithm>
#include <array>
#include <cctype>
#include <charconv>
#include <cmath>
#include <cstddef>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <deque>
#include <functional>
#include <list>
#include <map>
#include <memory>
#include <mutex>
#include <set>
#include <sstream>
#include <string>
#include <thread>
#include <type_traits>
#include <unordered_map>
#include <utility>
#include <vector>

#include "gl_cover.h"
#include "gl_game.h"
#include "gl_json.h"
#include "gl_meadow.h"
#include "gl_model.h"
#include "gl_world.h"

#if defined(_MSC_VER)
#pragma warning(pop)
#endif
#pragma pop_macro("IN")
#pragma pop_macro("OUT")
#pragma pop_macro("PI")
#pragma pop_macro("TEXT")
#pragma pop_macro("check")
#pragma pop_macro("interface")
#pragma pop_macro("max")
#pragma pop_macro("min")
#pragma pop_macro("verify")
THIRD_PARTY_INCLUDES_END
#if defined(_MSC_VER)
// to the end of the file that includes this one: the optimiser puts rules into the functions of this layer and then finds parts that are never reached. Unreal 5.8 and later make an error of that.
// It has to stand behind the line above, which brings back the old state.
// The other two: a local name that is also the name of a member (4458) or of something global of the engine (4459). Unreal makes an error of that. Our own build looks for it as well, but does not know all members of the engine
#pragma warning(disable : 4458 4459 4702)
#endif

namespace GlCore
{
	// ------------------------------------------------------------------ axes and units (DESIGN, section 2)
	/// a place: metres to centimetres
	inline FVector Place(const gl::V3& P) { return FVector(100 * P.x, -100 * P.y, 100 * P.z); }
	/// a direction, it keeps its length
	inline FVector Way(const gl::V3& D) { return FVector(D.x, -D.y, D.z); }
	/// a place: centimetres to metres
	inline gl::V3 Metres(const FVector& P) { return gl::V3(P.X / 100, -P.Y / 100, P.Z / 100); }
	/// place of a model
	FTransform Transform(const gl::Pose& At, double Size = 1);
	/// one copy of world.bin: M (3x4, rows) x translate(At), as Unreal wants it. Mirrored ones stay mirrored
	FMatrix Matrix(const float* M, const gl::V3& At);
	/// where an eye of the rules looks (gl::View, radians)
	FRotator Look(double Yaw, double Pitch, double Roll);

	// ------------------------------------------------------------------ texts
	FString Text(const std::string& Utf8);
	std::string Text(const FString& T);

	// ------------------------------------------------------------------ files
	/// A file of the game by the name that the rules use ("rail.line", "world.bin", "land/3_-2.glm"). In the editor it comes from the repository beside the project if it is there (../data, ../story, ../sounds, ../looks, ../models),
	/// otherwise from Content/Data; the finished game has only Content/Data. Any thread. False: there is no such file, or it cannot be read
	bool Read(const std::string& Name, std::vector<std::uint8_t>& Out);
	/// the same for the rules
	gl::Files Files();

	// ------------------------------------------------------------------ names of assets (DESIGN, section 3)
	/// every sign that may not stand in the name of an asset becomes _, only - becomes m
	FString Clean(const std::string& Name);
	/// "/Game/World/Models/one/SM_coach.SM_coach", "/Game/World/Models/land/SM_land_3_m2.SM_land_3_m2"
	FString Model(const std::string& Name);
	/// "/Game/World/Looks/MI_houses__wood_dark.MI_houses__wood_dark"
	FString Look(const std::string& Lib, const std::string& Slot);
	/// "/Game/World/Pictures/T_rock_face_03_diff.T_rock_face_03_diff"
	FString Picture(const std::string& Id);
	/// "/Game/World/Sounds/S_rail_roll.S_rail_roll"
	FString Sound(const std::string& Name);
}
