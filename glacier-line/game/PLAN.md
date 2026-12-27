# Glacier Line: The Lost Carriage

The plan for the game. It is a realistic mystery adventure in the valley of Glacier Line, for one
to four players online, made with Unreal Engine 5.9.

**Status, 27 December 2026:** the parts of the game are being made here, without Unreal. Nothing runs
in Unreal yet; that starts on a strong PC.

- **The valley** exists as game data: 7 by 8 kilometres of real laser scanned mountains with the bridge,
  the railway, the roads, the stream, two lakes, the village, the farm and the forests in it.
- **The rules** exist in plain C++ and are tested: the train on its real line, the cars and the post bus
  on the real canyon road, the boat in storm waves, the plants, the whole course of the story.
- **The story** is written: seven chapters with 63 steps, 48 conversations, three endings and the 24
  letters. A test has played it 6,000 times with random choices. Nobody got stuck.

## The game in short

Fifty years ago train 614 went into the mountain with three carriages and came out with two. The
driver was blamed. He was your grandfather. Today the old tunnel is closed for ever at sunset, and
this morning somebody left his watch on your table in the train. It was in the lost carriage.

You have one day.

You ride the train and drive it yourself, talk to the people in the village, get chased along the
lake road, cross the water in a storm, climb up behind the waterfall and find out what is in the
mountain. There is no shooting. The danger comes from height, water, darkness, speed and time.

## What really happened

The winter of 1974. The dam high up in the valley is almost finished, and 600 workers wait for their
pay. The money travels in the mail carriage of the night train, watched by the mail clerk Anna
Rieder, 23 years old. The driver Jakob Steiner has lent her his watch, because hers has stopped.

The builder of the dam, Viktor Grauholz, is broke and nobody knows it. His foreman Otto Kobel hides on
the train, closes the brake tap by hand and pulls the coupling. The signalman Ruedi, whose wife's
doctor Grauholz has paid, sets the points to a side track inside the tunnel. The army built it in secret
in 1943, and its gate is painted like rock. The mail carriage rolls in, and the gate closes behind it.
Jakob feels a jolt and sees a light in the mountain. Nobody believes him.

Anna has seen everything. Grauholz lets her choose: she disappears, or her little brother has an
accident in his quarry. She goes away. Ten years later she comes back under another name and opens
the café at the lake. Every day she looks up at the bridge.

The proof is still in the mountain: the brake tap that was closed by hand, which a driver cannot reach
while he drives, the list of the wages, and what Anna wrote on the wall with a pencil. Grauholz's son
knows that, and so he has the tunnel filled with concrete today.

**Seven paper bands.** The stolen money was packed in bundles, and every bundle had a paper band of the
bank. Grauholz spent it in the valley, so the bands are still there: in the old timetable in the cab, in
a frame below the church bells, on the contract of the café, in Ruedi's drawer, in the tin of the
boathouse, on a nail in Sepp's barn and in the foreman's lunch box. Whoever finds all seven can prove
that the house of the café was paid with the workers' wages.

## The people

| Who | What you should know |
| --- | --- |
| **You** | A young man of 19, the grandson of Jakob Steiner. You choose the name and the look. |
| **Mira Keller**, 22 | Student and reporter. She wants to print the story at once. Carries the camera. |
| **Tomas Weber**, 21 | Mechanic at the railway. He loses his job if you are caught. Carries the tools. |
| **Aylin Demir**, 24 | Mountain guide. Her father was hurt in Grauholz's quarry. Carries the rope. |
| **Nelly Brunner**, 75 | The old lady at the café. She is Anna Rieder. She sent the watch. |
| **Klara Brunner**, 45 | Nelly's daughter. Runs the café and does not know who her mother is. |
| **Ruedi Zaugg**, 81 | The signalman of that night. He wants to tell someone before it is too late. |
| **Martin Grauholz**, 58 | Owns the hotel, the boats and the firm that seals the tunnel. Friendly to everyone. |
| **The two in the silver car** | They work for Grauholz. They block roads, lock doors and take things away from you. The big one is Kobel, the son of the foreman. |
| **Beat Gerber**, 50 | Drives train 614 today. He knew your grandfather. |
| **Sepp**, 67 | The farmer above the village, with the green off-roader. He has seen lights at the waterfall. |

Mira, Tomas and Aylin are the persons your friends play. If you play alone, the computer plays them.
All persons are invented.

## The seven chapters

| | Chapter | Time | Where | What you do |
| --- | --- | --- | --- | --- |
| 1 | **Train 614** | Early morning | In the train, on the bridge | Find out who left the watch. The train stops on the bridge at a red signal that should be green. The driver lets you into the cab, and you drive the train over the bridge yourself. In the tunnel the headlight falls on a wall that is not rock. |
| 2 | **The village** | Morning | Station, street, church, café | Talk to people and decide whom you trust. An old photograph shows the train with three carriages. Stand exactly where it was taken, and the picture shows you what is missing today. |
| 3 | **The lake road** | Noon | In the car | Pick up the old signalman before the silver car does. A chase along the lake while the weather turns. |
| 4 | **Across the water** | Afternoon, storm | In the boat | Reach the old boathouse through the waves. Start the generator in the dark and find the sheet that is missing from the railway's map. |
| 5 | **Behind the waterfall** | Late afternoon | Farm, stream, gorge | Up the path, over wet rocks, along the rope. Behind the water is the way in. |
| 6 | **The lost carriage** | Evening | Inside the mountain | Lamps, old rails, rising water and switches. You find the carriage and the truth. Then the work outside starts too early, and the way back is closed. |
| 7 | **Sunset** | Last light | Tunnel and bridge | Beat comes with engine 614, but his hand is hurt. You couple the lost carriage, which has no brakes, and pull it uphill out of the mountain and over the bridge. The whole village stands at the other end. Then you decide what happens with the truth. |

**Three endings.** Print the story, and Grauholz falls, but the café falls with him, because he owns the
house. Leave the choice to Nelly. Or find all seven bands, and there is a way that saves both.

**If something goes wrong,** you go back to the last safe place. Nobody has to start again.

## Playing together

- **One to four players in the story.** One player starts the game and invites the others. Nobody has
  to pay for a server.
- **Everybody is in the same world.** You sit beside each other in the train, one drives the car and
  the others look out for the silver car, one steers the boat and one holds the lamp.
- **Everybody carries something the others need:** the watch, the camera, the tools, the rope. The watch
  ticks louder when a trace is near.
- **Some things need two.** One sets the points while the other drives. Alone you do them with the help
  of a friend whom the computer plays.
- **You can join and leave at any time.** The computer takes over for whoever leaves.

## After the story

In the lost carriage there is a mail bag with 24 letters (`story/letters.txt`). They are fifty years late. You bring them to
the people they were written to, by train, car, boat and on foot, and every letter tells a small
story of its own.

And there is the open valley, alone or with up to eight players:

- **Free ride:** every place and every vehicle, at any time of day and in any weather.
- **Timetable:** drive the train, brake gently, stop exactly at the platform.
- **Round the lake:** races with cars or boats.
- **Photo mode:** stop the time and take pictures.

## How it has to look

The measure is the film. Everything a player can walk up to has to look real from one metre away.

- Models in full detail, with real scanned stone, wood, metal and grass. No plain colours.
- Real daylight that moves from chapter to chapter: dawn, noon, storm, golden evening, night in the
  tunnel.
- People with real faces, eyes that look at you, and movement recorded from real people.
- Sound that fits the place: wheels on rail joints, the echo in the tunnel, wind on the bridge.
- 60 pictures a second on a strong PC, and settings for weaker ones.

## What exists and what is missing

| Exists | Has to be built |
| --- | --- |
| Six kilometres of railway with 11 bridges, 11 tunnels, masts and wires | The side track of 1943, the painted gate, signals |
| Engine 614 and the coaches, inside and out | The mail carriage of 1974, controls in the cab that work |
| Gorge, cliff, stream, waterfall, footpaths | The iron rings and the gallery behind the water |
| Village, church, houses, café, landing stage, farm | The station, rooms you can enter: café, church, boathouse |
| Canyon road, two lake roads, two forest tracks | Fences, road signs, the houses of Ruedi and of the Demir family |
| Four car models, the post bus, boats, and the rules how they drive | The motor boat, the old boathouse on the other shore |
| Driver, passengers, walkers, seated or walking | The people of the story, who talk and move freely |
| Mountains, forest, meadows, two lakes, sky | Weather, times of day, sound |

## How it is built

- **Unreal Engine 5.9,** the full desktop version. Lumen for light, Nanite for the models.
- **Multiplayer from the first day.** The player who starts the game is also the host. The host's copy
  decides where the train, the cars and the boats are, and the others see the same.
- **Epic Online Services** connect the players. They are free, and players reach each other directly
  or through Epic's relay.
- **MetaHumans** for the people of the story. Their tool is part of Unreal.
- **Rules in C++,** the level by scripts, so that everything can be built again at any time.
- **The train** runs on the line of the track. You can walk around in it while it moves.
- **Story and dialogue in plain text files** (`story/`), so that they can be changed without touching
  the game.
- **Rules tested without Unreal** (`core/`): `core/test/run.sh` drives the train, the cars and the boat
  and plays the whole story.

## Order of the work

1. **The valley in Unreal,** in full quality, and one person who walks through it.
2. **Everything drives:** train, car, boat.
3. **Two players** in the same train.
4. **Chapter 1,** from the first minute to the last. This is the first version people can play.
5. Chapters 2 to 7, one after the other.
6. The letters, the open valley and the races.
7. The finished game for Windows, ready to send to friends.

Each step is finished when it has been played on a real PC, alone and with two players.

## What it needs

- A Windows 11 PC with 32 GB of memory and a graphics card with at least 8 GB. For this game, 12 GB or
  more is better.
- Unreal Engine 5.9, from the Epic Games Launcher.
- For the online part, a free developer account at Epic. It can wait until step 3.
