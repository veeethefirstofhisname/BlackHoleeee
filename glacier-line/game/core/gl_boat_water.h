// How high the water stands in the two wooden boats, metres above the keel, from empty to the most they can hold; and which sheets of water there are. Written by tool/st_boat_bilge.py.
#pragma once
#include <array>

namespace gl { namespace tackle {
constexpr std::array<double, 33> kFillB{{0.020, 0.062, 0.087, 0.110, 0.131, 0.150, 0.170, 0.188, 0.206, 0.224, 0.241, 0.259, 0.276, 0.292, 0.309, 0.325, 0.342, 0.358, 0.374, 0.390, 0.406, 0.422, 0.437, 0.453, 0.469, 0.485, 0.500, 0.516, 0.531, 0.547, 0.562, 0.578, 0.593}};
constexpr std::array<double, 33> kFillA{{0.020, 0.061, 0.085, 0.106, 0.126, 0.146, 0.164, 0.182, 0.199, 0.216, 0.233, 0.250, 0.266, 0.282, 0.298, 0.314, 0.330, 0.346, 0.361, 0.377, 0.392, 0.407, 0.422, 0.438, 0.453, 0.468, 0.483, 0.498, 0.513, 0.528, 0.543, 0.558, 0.573}};
constexpr std::array<double, 7> kSheetZ{{0.055, 0.080, 0.110, 0.145, 0.190, 0.255, 0.350}};
constexpr std::array<double, 5> kSheetLean{{-9.000, -4.500, 0.000, 4.500, 9.000}};
}  // namespace tackle
}  // namespace gl
