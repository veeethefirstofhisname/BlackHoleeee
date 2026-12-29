// What one computer has to show and to play in this moment. The rules (gl_game.h) fill it once for every picture; the engine around
// them only draws it, plays the sounds and writes the words. So everything that matters can be tested without an engine.
// Metres, seconds, radians. Models look along +y, their right side is +x, z is up: Pose.forward is the +y of the model, -Pose.left its +x.
#pragma once
#include "gl_math.h"

namespace gl {

/// a place that rides on a bone of a person, for things at the ear, at the mouth, under the arm: bone 0 nothing, 1 head, 2 chest (spine_05), 3 the middle between the lips (turns with the head). from: where the rules think that bone is, in the same frame as the place; share: 0 to 1, how much of its movement the place takes over.
/// Without it the place is good for somebody of 1.72 m who stands still; gl_hands.h (hold, place) brings it to the real bone
struct Follow { int bone = 0; V3 from; double share = 1; };
/// what a hand holds or touches: the point in the middle of the closed fingers, the direction of the bar (nothing: the hand stays as the arm brings it), how tight: 1 fist, .6 around a rail, 0 loose, -.2 flat on a table
struct Grip { bool on = false; V3 at, along; double tight = .6; Follow with; };
/// what makes a person alive, for the program that moves the bones (gl_body.h). All places are in the frame of Drawn::at: the valley, or the model of the thing that carries the person
struct Life {
    std::string doing;                                // a movement that one is busy with ("read", "wave"); nothing: as it comes
    bool looks = false; V3 look;                      // the point one looks at; false: looks around as people do
    std::string says; double said_for = 0, say_takes = 0; std::string sounds;       // what one says now, seconds since it began, length of the voice (0: nobody knows), what the mouth does (Speech::play)
    bool listens = false; int mood = 0;               // 0 calm, 1 glad, 2 sad, 3 worried, 4 angry, 5 surprised, 6 tired
    std::array<Grip, 2> hold;                         // left hand, right hand
    bool wheel = false; V3 hub, axis; double rim = .19, turned = 0;         // both hands at a steering wheel: its middle, the way from the wheel to the driver, its radius, how far it is turned (radians, grows to the right)
    double seat = 0;                                  // height of the seat above at; 0: a chair
    double feet_from = -9, feet_to = 9, feet_side = 0; // seated: how far ahead of him his ankles have room (behind the front seats of a car), and how far to the right he puts them, metres
    V3 push;                                          // how the vehicle speeds up, m/s2, x right, y ahead, seen from the person
    bool uneven = false;                              // stands on the ground of the valley: ask how high it is under each foot
    bool free = true;                                 // may turn round by itself towards what one looks at (players: false)
    double beat = -1;                                 // 0 to 1: where in the movement `doing` he is, for whoever keeps time with a thing (oars); less than 0: the movement runs by itself
};

/// a model that stands or moves somewhere. The same thing keeps the same key from picture to picture.
/// If a model <name>_glass exists as well, it belongs to it and moves with it (the engine looks that up).
struct Drawn {
    std::uint64_t key = 0; std::string model; Pose at; double size = 1;
    std::uint32_t lamps = 0;                          // which lamps burn: 1 front, 2 rear, 4 brake, 8 inside, 16 left indicator, 32 right indicator
    std::uint64_t on = 0;                             // not 0: fixed to the thing with this key; then at is a place in the model of that thing and hardly ever changes (a door in a carriage)
    std::string act; double act_time = 0;             // people that move: name of the movement ("stand", "walk", "run", "crouch", "swim", "fall", "sit", "drive") and its clock (walking: metres that were walked)
    bool own = false;                                 // belongs to the player at this computer (own body, own vehicle)
    Life life;                                        // people only
    Follow with; std::uint64_t whose = 0;             // a thing in somebody's hands that rides on a bone of the person with the key whose (hands::place); he stands before it in the list
};

/// a lamp that moves or changes. The lamps that never change stand in the list of the world (gl_world.h)
struct Shining { std::uint64_t key = 0; V3 at, to{0, 0, -1}; double r = 1, g = 1, b = 1; double lumen = 800, reach = 20, inner = 0, outer = 0, size = .03; bool shadow = false; };     // outer 0: shines everywhere, otherwise half the angle of the cone

/// a sound. loop: goes on as long as it is in the list; otherwise it is played once when its key appears for the first time
struct Heard { std::uint64_t key = 0; std::string sound; V3 at; double volume = 1, pitch = 1, near = 3, far = 120; bool loop = true, head = false, stops = false; double from = 0; double behind = 0; };                                     // behind: 1 when a wall is between it and the ear: it sounds dull (gl_room.h). near: full volume inside, far: silent outside. head: in the ears, without a place. stops: a voice, which ends when it leaves the list and waits while the clock stands still; from: seconds of it that are over already, for whoever comes later

/// the eye
struct View { V3 at; double yaw = 0, pitch = 0, roll = 0, fov = 78; double shake = 0; bool inside = false, under_water = false; };                                                            // yaw: 0 looks to +y, grows towards +x; roll grows when the head leans to the right. fov: across, degrees. inside: in a room or vehicle

/// weather and time of the day; every number moves slowly by itself
struct Air { double clock = 10.5; int day = 0; double cloud = .3, rain = 0, fog = .1, wind = .2, wind_heading = 0, wet = 0, flash = 0, storm = 0; };                                              // clock in hours; wet: how wet the ground is; flash: lightning now

/// everything that is written on the screen
struct Words {
    std::string title, under_title; double title_left = 0;                                                                   // big text in the middle for some seconds
    std::string goal; std::vector<std::string> extras;                                                                       // what to do now
    std::string who, said, line; std::vector<std::string> answers; int chosen = 0;                                           // the conversation; line: number of the spoken line for its voice
    std::string hint; std::vector<std::string> news;                                                                         // "E  Get in"; short messages at the edge
    std::string page_title, page;                                                                                            // a letter or a map that is being read
    struct Card { std::string name, line, who; bool chosen = false; }; std::vector<Card> cast; int cast_mark = -1; std::string code;            // who one can be (gl_cast.h): who has this part, and whether he has chosen it himself; the marked one, -1: nothing to choose now; the code for the friends (GlPlay.cpp)
    std::vector<std::string> signs; int sign_mark = -1;                                                                      // the row of signs while its key is held (gl_sign.h)
    std::string together; std::vector<std::string> sees;                                                                     // several players: who is ready for the next line, who answers; the answers that somebody else chooses now
    std::string ride;                                                                                                        // "train", "car", "boat" or nothing: which instruments
    double kmh = 0, limit = 0, lever = 0, air = 0, gas = 0, rpm = 0; int gear = 0; bool hand_brake = false, slipping = false;
    std::vector<std::pair<std::string, V3>> names;                                                                           // other players and where their heads are
    double black = 0;                                                                                                        // 0 clear picture, 1 black
    std::string lesson;                                                                                                      // keys that are told now, below the hint: "{gas} more power      {brake} electric brake" (gl_teach.h)
};

/// the waves of the big lake now: the shader gets the same numbers as the boats feel
struct LakeNow { std::array<double, 8> height{}, phase{}, number{}, heading{}; };

/// what the two motors of a gamepad do, 0 to 1: the slow heavy one and the quick light one (gl_feel.h)
struct Feel { double low = 0, high = 0; };
/// what the player has chosen in the settings, as far as the rules have to know it. follow: the view of a driver turns back to the road; shaking: how much the head moves when walking, 0 to 1
struct Likes { bool follow = true; double shaking = 1; };

/// the place around the ear (gl_room.h). closed: 0 under the sky, 1 in a room; size: mean way to the walls, metres; hard: 0 cloth and grass, 1 stone; wet: how much of the reverberation rooms::echoes()[kind] is mixed in
struct Room { enum Kind { Open, Coach, Chamber, Church, Tunnel, Gallery }; Kind kind = Open; double closed = 0, size = 40, hard = 0, wet = 0; };

struct Show { Room room; double time = 0; unsigned saves = 0; std::vector<Drawn> things; std::vector<Shining> lights; std::vector<Heard> sounds; View view; Air air; Words words; LakeNow lake; Feel feel; };      // saves: grows when the host should write Session::save() to the disk

/// what the hands of one player do. Every device (keys, mouse, gamepad) is turned into this by the engine
struct Hands {
    double ahead = 0, side = 0;                       // -1 to 1: walking, and gas / steering on a keyboard
    double yaw = 0, pitch = 0;                        // where the player looks, radians, added up by the engine (yaw grows to the right, pitch up)
    double gas = 0, brake = 0, steer = 0;             // triggers and stick of a gamepad, 0 to 1 and -1 to 1 (+1 right)
    bool run = false, jump = false, crouch = false, use = false, back = false, horn = false, lamps = false, hand_brake = false, camera = false, next = false, sand = false, emergency = false, change = false;     // held down now. change: the train the other way round
    int answer = 0;                                   // 1 to 9: chosen answer in a conversation
    double lever = 0, air = 0;                        // change of the driver's lever and of the air brake: -1, 0, +1 while the key is held
    bool behind = false;                              // held down now: looks back in a seat
    bool sign = false; int pick = 0;                  // held down now: a sign to the others; pick: up (-1) or down (+1) in the list of the parts, while Words::cast is there
};

}  // namespace gl
