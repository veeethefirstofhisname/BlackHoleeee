// What a foot comes down on, and how that sounds: the same table for the own feet (Play::foot) and for those of everybody else (gl_ears.h).
#pragma once
#include <algorithm>
#include <string>
#include "gl_hull.h"
#include "gl_trail.h"

namespace gl { namespace tread {

/// the middle word of step_gravel_3 in sounds.json
inline const char* ground(Ground g) { static const char* const kind[] = {"stone", "grass", "gravel", "asphalt", "stone", "wood", "metal", "snow", "forest", "mud"}; return kind[std::min<std::size_t>(static_cast<std::size_t>(g), 9)]; }
/// one of the five sounds of this ground. wet: metres of water above it; dice: any number
inline std::string step(Ground g, double wet, std::uint32_t dice) { return std::string("step_") + (wet > .06 ? "water" : ground(g)) + "_" + std::to_string(1 + dice % 5); }
/// metres from one step to the next
inline double stride(Act a) { return a == Act::Run ? 1.12 : a == Act::Crouch ? .55 : .74; }

}}  // namespace gl::tread
