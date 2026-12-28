// Runs the game with the stand-ins: engine, map, player, pictures, keys, a friend at a second computer. Prints what stands in the world, what is heard and what is written on the screen, and looks for everything that would go wrong in Unreal.
//   run_game [words]          without words: the menu, then ten seconds of the open valley
//   sec=10                    so many seconds are played after the beginning                chapter=c1    begins this chapter; c1,c2,c3 one after the other, back to the menu between them
//   keys="1 W+ 4 W- 5 E"      seconds after the beginning and names of keys: + pressed, - let go, nothing: pressed shortly. LeftX=0.5 a stick, Mouse=dx,dy the mouse
//   enter                     begins like a player: Enter in the menu, not with a call     friend        a second computer joins (host: only waits for friends)
//   people                    acts as if the people were in the project already            place=A,B     only these actors stand in the map (GlSky, GlWorld)
//   world                     compares every copy in the world with data/world.bin          meadow        prints how many plants stand around the eye
//   import=20                 brings so many models in with GlImport and compares them with the files
//   svg=FOLDER                pictures of the menu and of the screen in the game           log           every line of the log
//   fps=60  size=1920x1080    pictures in a second, window                                  fast          does not wait for the clock: the meadow and the sounds stay behind
//   trace                     prints twice a second where the eye is
//   drop                      with friend: the host ends the connection of the friend, and plays on for 3 s
//   wait=300                  so many seconds of the clock are allowed until the menu, the valley and the friend are there
// The end of the program says how many mistakes were found; its exit code is 1 when there was one. FAKE_STOP="words of a message" gdb -batch -ex run -ex bt --args run_game ... shows where a mistake comes from
#include "FakeGame.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "Components/PointLightComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/Engine.h"
#include "Engine/GameInstance.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/PlayerController.h"
#include "GameFramework/PlayerStart.h"
#include "HAL/PlatformTime.h"
#include "Materials/MaterialInterface.h"
#include "GlHud.h"
#include "GlMeadow.h"
#include "GlPlay.h"
#include "GlPlayer.h"
#include "GlSky.h"
#include "GlTheatre.h"
#include "GlWorld.h"
#if WITH_EDITOR
#include "GlImport.h"
#include "MeshDescription.h"
#include "StaticMeshAttributes.h"
#endif
#include "GlCore.h"
#include <chrono>
#include <cstdio>
#include <cstdlib>
#include <filesystem>
#include <fstream>
#include <iterator>
#include <map>
#include <string>
#include <thread>
#include <unordered_map>
static std::map<std::string, std::string> Args; static bool Has(const char* k) { return Args.count(k) > 0; } static double Num(const char* k, double d) { return Has(k) ? std::atof(Args[k].c_str()) : d; } static std::string Word(const char* k, const char* d = "") { return Has(k) ? Args[k] : d; }
static double Real() { return std::chrono::duration<double>(std::chrono::steady_clock::now().time_since_epoch()).count(); } static double Step = 1. / 60, Slowest = 0, Sum = 0; static int Pictures = 0;
static void Title(const std::string& t) { std::printf("\n---- %s\n", t.c_str()); std::fflush(stdout); }
static void One() { static double next = 0; const double a = Real(); fake::Picture(Step); const double d = Real() - a; Sum += d; Slowest = std::max(Slowest, d); ++Pictures; if (Has("fast")) return; next = std::max(next + Step, a); const double w = next - Real(); if (w > 0) std::this_thread::sleep_for(std::chrono::duration<double>(w)); }          // as many pictures in a second as in the game: threads and sounds need real time
static void Speed(const char* What) { if (Pictures) std::printf("%s: %d pictures, %.2f ms each, slowest %.1f ms (rules, actors and widgets only, nothing is drawn)\n", What, Pictures, 1000 * Sum / Pictures, 1000 * Slowest); Sum = Slowest = 0; Pictures = 0; }
static const char* Name(EGlState s) { return s == EGlState::Reading ? "Reading" : s == EGlState::Menu ? "Menu" : s == EGlState::Joining ? "Joining" : "Playing"; }
static UGlPlay* Play(UGameInstance* g) { return g ? g->GetSubsystem<UGlPlay>() : nullptr; }
static void Screen(const char* File, UGameInstance* g = nullptr) { for (const std::string& w : fake::Words(g)) std::printf("  %s\n", w.c_str()); if (Has("svg")) fake::Svg(Word("svg") + "/" + File + ".svg", g); }
/// pictures until the game is in this state; the worker threads need real time
static bool Until(UGameInstance* g, EGlState s, double Seconds) { const double a = Real(); while (Real() - a < Seconds) { One(); UGlPlay* p = Play(g); if (p && p->State() == s) { std::printf("%s after %.1f s and %d pictures\n", Name(s), Real() - a, Pictures); return true; } } UGlPlay* p = Play(g); fake::Wrong(std::string("the game does not get to the state ") + Name(s) + ", it is in " + (p ? Name(p->State()) : "no subsystem") + (p ? ", progress " + std::to_string(p->Progress()) + ", trouble: " + fake::Narrow(p->Trouble()) : "")); return false; }
struct FPress { double At; FKey Key; int Kind; double X, Y; };          // Kind 0 press, 1 down, 2 up, 3 axis, 4 mouse
static std::vector<FPress> Presses(const std::string& s) { std::vector<FPress> o; size_t i = 0; auto next = [&] { while (i < s.size() && s[i] == ' ') ++i; const size_t a = i; while (i < s.size() && s[i] != ' ') ++i; return s.substr(a, i - a); }; for (std::string t = next(); !t.empty(); t = next()) { FPress p{std::atof(t.c_str()), FKey(), 0, 0, 0}; std::string k = next(); if (k.empty()) break; const size_t e = k.find('='); if (e != std::string::npos) { p.X = std::atof(k.c_str() + e + 1); const size_t c = k.find(',', e); p.Y = c == std::string::npos ? 0 : std::atof(k.c_str() + c + 1); p.Kind = k.substr(0, e) == "Mouse" ? 4 : 3; k = k.substr(0, e) == "LeftX" ? "Gamepad_LeftX" : k.substr(0, e) == "LeftY" ? "Gamepad_LeftY" : k.substr(0, e) == "RightX" ? "Gamepad_RightX" : k.substr(0, e) == "RightY" ? "Gamepad_RightY" : k.substr(0, e); } else if (k.back() == '+') { p.Kind = 1; k.pop_back(); } else if (k.back() == '-') { p.Kind = 2; k.pop_back(); } p.Key = FKey(*fake::Wide(k)); if (p.Kind != 4 && !p.Key.IsValid()) fake::Wrong("keys: there is no key " + k); o.push_back(p); } return o; }
static void Press(FKey k, UGameInstance* g = nullptr) { fake::Key(k, true, g); One(); One(); fake::Key(k, false, g); One(); }
/// one line about the eye
static void Where(UGameInstance* g) { const gl::Show& s = Play(g ? g : fake::Game())->Now(); std::printf("    %7.1f s  eye %.1f %.1f %.1f m, looks %.0f %.0f degrees%s%s\n", s.time, s.view.at.x, s.view.at.y, s.view.at.z, s.view.yaw * 57.2957795, s.view.pitch * 57.2957795, s.words.ride.empty() ? "" : ", in ", s.words.ride.c_str()); }
static void Sit(double Seconds, std::vector<FPress> p = {}, UGameInstance* g = nullptr) { double Told = 0; std::vector<std::pair<double, FKey>> up; for (double t = 0; t < Seconds; t += Step) { for (FPress& x : p) if (x.At >= 0 && t >= x.At) { x.At = -1; if (x.Kind == 3) fake::Axis(x.Key, (float)x.X, g); else if (x.Kind == 4) fake::Mouse(x.X, x.Y, g); else { fake::Key(x.Key, x.Kind != 2, g); if (x.Kind == 0) up.push_back({t + .1, x.Key}); } } for (auto& u : up) if (u.first >= 0 && t >= u.first) { fake::Key(u.second, false, g); u.first = -1; } One(); if (Has("trace") && t >= Told) { Told = t + .5; Where(g); } } }
/// what the rules want to show against what stands in the world
static void Compare(UGameInstance* g) { UGlPlay* p = Play(g); if (!p) return; const gl::Show& n = p->Now(); FVector at; FRotator turn; float fov; fake::Camera(g->GetWorld(), at, turn, fov); const FVector want = GlCore::Place(n.view.at); std::printf("rules: %d things, %d lights, %d sounds; eye at %.1f %.1f %.1f m, camera %.0f cm away from it, field of view %.1f (rules %.1f), clock %.2f, rain %.2f, cloud %.2f\n", (int)n.things.size(), (int)n.lights.size(), (int)n.sounds.size(), n.view.at.x, n.view.at.y, n.view.at.z, (at - want).Size(), fov, n.view.fov, n.air.clock, n.air.rain, n.air.cloud); if ((at - want).Size() > 60) fake::Wrong("the camera is not where the rules have the eye");
	if (n.things.size() < 60) for (const gl::Drawn& d : n.things) std::printf("    %-28s %9.2f %9.2f %8.2f%s%s\n", d.model.c_str(), d.at.at.x, d.at.at.y, d.at.at.z, d.act.empty() ? "" : ("  " + d.act).c_str(), d.own ? "  own" : ""); }
/// every copy in the world against the list: three points of the model have to stand where the rules put them. Works for mirrored ones too
static void World(UWorld* w) {
	std::vector<std::uint8_t> b; gl::WorldList l; if (!GlCore::Read("world.bin", b) || !l.read(b)) { std::printf("no world.bin, or it cannot be read\n"); return; }
	struct FCopy { FVector P[3]; bool bUsed = false; }; struct FKind { std::vector<FCopy> Copies; std::unordered_map<std::string, std::vector<size_t>> Near; }; std::map<std::string, FKind> kinds; const FVector Test[3] = {FVector(0, 0, 0), FVector(150, -40, 20), FVector(-30, 90, 260)}; const auto cell = [](const FVector& p, int x, int y, int z) { return std::to_string((long long)std::floor(p.X / 50) + x) + " " + std::to_string((long long)std::floor(p.Y / 50) + y) + " " + std::to_string((long long)std::floor(p.Z / 50) + z); };
	size_t stand = 0, want = 0, missing = 0, mirrored = 0; double worst = 0; for (TActorIterator<AGlWorld> i(w); i; ++i) { TArray<UStaticMeshComponent*> c; i->GetComponents(c); for (UStaticMeshComponent* s : c) { if (!s->GetStaticMesh() || !s->IsRegistered()) continue; FKind& k = kinds[fake::Narrow(s->GetStaticMesh()->GetPathName())]; const FTransform to = s->GetComponentTransform(); const auto add = [&](const std::function<FVector(const FVector&)>& f) { FCopy o; for (int j = 0; j < 3; ++j) o.P[j] = f(Test[j]); k.Near[cell(o.P[0], 0, 0, 0)].push_back(k.Copies.size()); k.Copies.push_back(o); ++stand; }; if (const UInstancedStaticMeshComponent* m = Cast<UInstancedStaticMeshComponent>(s)) { for (const FInstancedStaticMeshInstanceData& d : m->PerInstanceSMData) add([&](const FVector& p) { return to.TransformPosition(FVector(d.Transform.TransformPosition(p))); }); } else add([&](const FVector& p) { return to.TransformPosition(p); }); } }
	std::map<std::string, int> lost; for (const gl::WorldGroup& g : l.groups) { const gl::WorldModel& m = l.models[g.model]; const auto k = kinds.find(fake::Narrow(GlCore::Model(m.name))); for (size_t i = 0; i < g.count; ++i) { ++want; const float* q = g.m.data() + 12 * i; mirrored += q[0] * (q[5] * q[10] - q[6] * q[9]) - q[1] * (q[4] * q[10] - q[6] * q[8]) + q[2] * (q[4] * q[9] - q[5] * q[8]) < 0; FVector p[3]; for (int j = 0; j < 3; ++j) p[j] = GlCore::Place(g.put(i, GlCore::Metres(Test[j]) + m.at)); FCopy* best = nullptr; double bad = 1e9; if (k != kinds.end()) for (int x = -1; x <= 1; ++x) for (int y = -1; y <= 1; ++y) for (int z = -1; z <= 1; ++z) { const auto f = k->second.Near.find(cell(p[0], x, y, z)); if (f == k->second.Near.end()) continue; for (const size_t o : f->second) { FCopy& c = k->second.Copies[o]; if (c.bUsed) continue; double d = 0; for (int j = 0; j < 3; ++j) d = std::max(d, (c.P[j] - p[j]).Size()); if (d < bad) { bad = d; best = &c; } } } if (best && bad < 20) { best->bUsed = true; worst = std::max(worst, bad); } else { ++missing; ++lost[m.name]; } } }
	std::printf("the list: %d models, %d copies (%d mirrored), %d lamps. In the world: %d copies, %d of the list are not there or not at their place, largest distance of the others %.3f cm\n", (int)l.models.size(), (int)want, (int)mirrored, (int)l.lamps.size(), (int)stand, (int)missing, worst); int shown = 0; for (auto& x : lost) if (shown++ < 12) std::printf("    not right: %s x %d\n", x.first.c_str(), x.second); if (missing || stand != want) fake::Wrong("the valley in the world is not the valley of the list");
}
/// a project folder of its own below the saved games, with links to the lists and settings of the real one: the import writes its meshes there, and the finished game reads its files only from Content/Data, where gl_files.py puts them
static std::string Elsewhere(bool bModels) {
	namespace fs = std::filesystem; const std::string real = fake::Where().Project, base = fake::Where().Saved + "elsewhere/"; fs::remove_all(base); fs::create_directories(base + "project/Content/Data"); for (const char* s : {"../looks", "../sounds", "../models", "Config", "Content/Python"}) if (bModels || std::string(s) != "../models") fs::create_directory_symlink(fs::canonical(real + s), base + (s[0] == '.' ? std::string(s + 3) : "project/" + std::string(s)));
	for (const char* s : {"../data", "../story"}) for (const auto& e : fs::directory_iterator(real + s)) if (const std::string f = e.path().filename().string(); e.is_regular_file() && f[0] != '.') fs::create_symlink(fs::canonical(e.path()), base + "project/Content/Data/" + f); fs::create_symlink(fs::canonical(real + "../sounds/sounds.json"), base + "project/Content/Data/sounds.json"); fake::Where().Project = base + "project/"; return base;
}
#if WITH_EDITOR
/// so many models, taken evenly out of all, through GlImport into a project of its own. Every mesh is compared with its file at the moment when it is saved
static void Import(int Many) {
	namespace fs = std::filesystem; const std::string models = fs::canonical(fake::Where().Project + "../models").string() + "/", base = Elsewhere(false);
	std::vector<std::string> all; for (const auto& e : fs::recursive_directory_iterator(models)) if (e.path().extension() == ".glm") { const std::string s = e.path().string(); all.push_back(s.substr(models.size(), s.size() - models.size() - 4)); } std::sort(all.begin(), all.end()); std::map<std::string, std::string> file; TArray<FString> files, names; const size_t step = std::max<size_t>(1, all.size() / (size_t)std::max(1, Many)); for (size_t i = 0; i < all.size(); i += step) { files.Add(fake::Wide(models + all[i] + ".glm")); names.Add(fake::Wide(all[i])); file[fake::Narrow(GlCore::Model(all[i]))] = models + all[i] + ".glm"; }
	struct FSum { int Models = 0, Nanite = 0, Lods = 0, Grey = 0; double Triangles = 0, Turned = 0, Far = 0, Off = 0, Simple = 0; }; std::map<std::string, FSum> sums; std::vector<std::pair<double, std::string>> odd; int done = 0;
	fake::OnSaved() = [&](UObject* o) { UStaticMesh* m = Cast<UStaticMesh>(o); if (!m) return; const std::string name = fake::Narrow(m->GetPathName()); if (!file.count(name)) { fake::Wrong("a mesh with a name that nobody expects: " + name); return; } std::ifstream in(file[name], std::ios::binary); const std::vector<std::uint8_t> b((std::istreambuf_iterator<char>(in)), std::istreambuf_iterator<char>()); gl::Model g; std::string e; if (!gl::read_model(b.data(), b.size(), g, e)) { fake::Wrong(name + ": " + e); return; } ++done;
		FMeshDescription* d = m->GetMeshDescription(0); if (!d || d->Vertices().Num() != (int32)g.nv) { fake::Wrong(name + ": the points of the file are not all there"); return; } FStaticMeshAttributes A(*d); const auto P = A.GetVertexPositions(); const auto N = A.GetVertexInstanceNormals(); const auto U = A.GetVertexInstanceUVs(); FSum& s = sums[g.kind]; ++s.Models; s.Nanite += m->HasValidNaniteData(); s.Lods += m->GetNumLODs(); s.Simple += m->GetNumTriangles(0);
		for (uint32 i = 0; i < g.nv; ++i) { const FVector want = GlCore::Place(gl::V3(g.point[3 * i], g.point[3 * i + 1], g.point[3 * i + 2])); s.Far = std::max(s.Far, (FVector(P[FVertexID((int32)i)]) - want).Size()); if (g.channels >= 2) { const FVector2f u = U.Get(FVertexInstanceID((int32)i), 0); s.Off = std::max({s.Off, (double)std::abs(u.X - g.channel[i * (size_t)g.channels]), (double)std::abs(u.Y - (1 - g.channel[i * (size_t)g.channels + 1]))}); } }
		const double turned = s.Turned; std::map<std::string, int> want, have; for (const gl::ModelPart& q : g.parts) for (uint32 k = q.first; k < q.first + q.count; ++k) { const uint32* c = &g.corner[3 * (size_t)k]; if (c[0] != c[1] && c[1] != c[2] && c[2] != c[0]) ++want[q.slot]; } for (int32 k = 0; k < d->Triangles().Num(); ++k) { const TArrayView<const FVertexInstanceID> c = d->GetTriangleVertexInstances(FTriangleID(k)); ++have[fake::Narrow(A.GetPolygonGroupMaterialSlotNames()[d->GetTrianglePolygonGroup(FTriangleID(k))].ToString())]; const FVector3f a = P[d->GetVertexInstanceVertex(c[0])], x = P[d->GetVertexInstanceVertex(c[1])] - a, y = P[d->GetVertexInstanceVertex(c[2])] - a; ++s.Triangles; if (!g.normal.empty()) s.Turned += FVector3f::DotProduct(FVector3f::CrossProduct(y, x), N[c[0]] + N[c[1]] + N[c[2]]) < 0; }
		if (g.nt > 0 && s.Turned - turned > .25 * g.nt) odd.push_back({(s.Turned - turned) / g.nt, g.name}); if (want != have) fake::Wrong(name + ": the triangles do not belong to the same materials as in the file"); for (const FStaticMaterial& q : m->GetStaticMaterials()) if (!q.MaterialInterface || q.MaterialInterface->GetName() == TEXT("WorldGridMaterial")) ++s.Grey; };
	const int32 n = UGlImport::ImportModels(files, names); std::printf("%d of %d models made, %d compared, %d failed\n", n, files.Num(), done, UGlImport::FailedModels().Num()); for (auto& k : sums) std::printf("    %-6s %4d models, %.2f million triangles (%.2f in the simple copies), %d with Nanite, %.1f LODs, %d slots with the grey material; points at most %.4f cm away, picture places %.5f; %.3f %% of the triangles look against their normals\n", k.first.c_str(), k.second.Models, k.second.Triangles / 1e6, k.second.Simple / 1e6, k.second.Nanite, (double)k.second.Lods / k.second.Models, k.second.Grey, k.second.Far, k.second.Off, 100 * k.second.Turned / std::max(1., k.second.Triangles)); std::sort(odd.rbegin(), odd.rend()); if (!odd.empty()) std::printf("    %d models with more than a quarter of such triangles:", (int)odd.size()); for (size_t i = 0; i < odd.size() && i < 16; ++i) std::printf(" %s %.0f %%", odd[i].second.c_str(), 100 * odd[i].first); if (!odd.empty()) std::printf("\n"); if (n != files.Num() || done != n) fake::Wrong("not every model was made");
	int old = 0; for (int32 i = 0; i < files.Num(); ++i) old += UGlImport::ModelIsNew(names[i], files[i]); const int before = done; const int32 again = UGlImport::ImportModels(files, names); std::printf("the second time: %d of them count as new, %d good, %d made again\n", old, again, done - before); if (old || again != n || done != before) fake::Wrong("models that are up to date are made again"); UGlImport::MakeAll(true); files.SetNum(1); names.SetNum(1); UGlImport::ImportModels(files, names); if (done != before + 1) fake::Wrong("MakeAll does not make a model again"); fake::OnSaved() = nullptr; fs::remove_all(base);
}
#endif
static UGameInstance* Friend() { UGameInstance* f = fake::Guest(TEXT("Friend")); if (!Until(f, EGlState::Menu, Num("wait", 300))) return f; FGlStart s; s.Address = TEXT("127.0.0.1"); Play(f)->Begin(s); Until(f, EGlState::Playing, Num("wait", 300)); return f; }
static int End() { const fake::Counters& c = fake::Count(); std::printf("%d errors in the log, %d warnings, %d checks, %d ensures, %d mistakes found by the stand-ins, %d hints\n", c.Errors, c.Warnings, c.Checks, c.Ensures, c.Wrong, c.Hints); return c.Errors + c.Checks + c.Ensures + c.Wrong ? 1 : 0; }
int main(int n, char** v) {
	for (int i = 1; i < n; ++i) { const std::string a = v[i]; const size_t e = a.find('='); Args[a.substr(0, e)] = e == std::string::npos ? "" : a.substr(e + 1); } Step = 1 / Num("fps", 60);
	const char* out = std::getenv("OUT"); fake::Where().Project = Word("project", "../"); fake::Where().Saved = (out ? std::string(out) : std::string("/tmp/glacier-line-test")) + "/saved/"; if (fake::Where().Project[0] != '/') { char t[4096]; if (!realpath(fake::Where().Project.c_str(), t)) return 2; fake::Where().Project = std::string(t) + "/"; }
	if (!Has("log")) fake::Listener() = [](const std::string& c, const std::string& t, int k) { if (k <= 3 || c == "LogGlacierLine") std::printf("%s: %s%s\n", c.c_str(), k <= 2 ? "ERROR: " : k == 3 ? "WARNING: " : "", t.c_str()); };
	if (Has("people")) fake::Pretend().push_back("/Game/World/People/"); const std::string place = Word("place", "GlSky,GlWorld");
	fake::Map(TEXT("/Game/Maps/Valley"), [&](UWorld* w) { fake::Place(w, APlayerStart::StaticClass(), FVector(0, 0, 200)); if (place.find("GlSky") != std::string::npos) fake::Place(w, AGlSky::StaticClass(), FVector::ZeroVector); if (place.find("GlWorld") != std::string::npos) fake::Place(w, AGlWorld::StaticClass(), FVector::ZeroVector); });
#if WITH_EDITOR
	if (Has("import")) { Title("import"); Import((int)Num("import", 20)); return End(); }
#else
	Elsewhere(true);
#endif
	Title("start"); fake::Boot(false); if (Has("size")) { int x = 1920, y = 1080; std::sscanf(Word("size").c_str(), "%dx%d", &x, &y); fake::Window(x, y); } UGameInstance* g = fake::Game(); One(); Screen("reading"); if (!Until(g, EGlState::Menu, Num("wait", 300))) { std::printf("%s", fake::Stands(g->GetWorld()).c_str()); fake::Shutdown(); return 1; }
	Speed("reading"); Sit(1.5); Title("menu"); Screen("menu"); std::printf("%s", fake::Stands(g->GetWorld()).c_str()); if (Has("world")) World(g->GetWorld());
	std::string chapters = Word("chapter"); for (size_t k; (k = chapters.find(',')) != std::string::npos; chapters.erase(0, k + 1)) { FGlStart s; s.Chapter = fake::Wide(chapters.substr(0, k)); Title("chapter " + chapters.substr(0, k)); Play(g)->Begin(s); Until(g, EGlState::Playing, Num("wait", 300)); Sit(Num("sec", 10), Presses(Word("keys"))); Compare(g); Screen(chapters.substr(0, k).c_str()); Speed("playing"); Play(g)->ToMenu(); Until(g, EGlState::Menu, Num("wait", 300)); Sit(1); }
	Title("the game begins"); if (Has("enter")) Press(EKeys::Enter); else { FGlStart s; s.Chapter = fake::Wide(chapters); s.bFriends = Has("friend") || Has("host"); Play(g)->Begin(s); } Until(g, EGlState::Playing, Num("wait", 300)); UGameInstance* f = Has("friend") ? Friend() : nullptr; Speed("beginning"); Sit(Num("sec", 10), Presses(Word("keys"))); Speed("playing");
	Title("after " + std::to_string((int)Num("sec", 10)) + " s"); Compare(g); std::printf("%s", fake::Stands(g->GetWorld()).c_str()); Title("on the screen"); Screen("game"); if (f) { Title("at the friend's computer"); Compare(f); std::printf("%s", fake::Stands(f->GetWorld()).c_str()); Screen("friend", f); const fake::Net& l = fake::Line(); std::printf("line: %d calls, %d bytes, biggest %d, %d lost\n", l.Sent, l.Bytes, l.Biggest, l.Lost); }
	if (f && Has("drop")) {
		Title("the host ends the connection of the friend"); const auto Row = [&](const char* When) { int Players = 0; for (FConstPlayerControllerIterator i = g->GetWorld()->GetPlayerControllerIterator(); i; ++i) ++Players; std::printf("%s: host %s, %d players in his world; friend %s, %s\n", When, Name(Play(g)->State()), Players, Name(Play(f)->State()), fake::Narrow(Play(f)->Trouble()).c_str()); };
		Row("before"); for (FConstPlayerControllerIterator i = g->GetWorld()->GetPlayerControllerIterator(); i; ++i) if (AGlPlayerController* c = Cast<AGlPlayerController>(i->Get()); c && c->Number > 0) c->Drop(); Row("in the same moment"); Sit(.2); Row("after 0.2 s"); Sit(1.5); Row("after 1.7 s"); Sit(1); Row("after 2.7 s");
	}
	if (Has("meadow")) for (TActorIterator<AGlMeadow> i(g->GetWorld()); i; ++i) std::printf("meadow: %d plants\n", i->Plants());
	Title("pause and back to the menu"); Press(EKeys::Escape); Sit(.5); Screen("pause"); Play(g)->ToMenu(); Until(g, EGlState::Menu, Num("wait", 300)); Sit(1); if (f) { std::printf("the friend: %s, %s\n", Name(Play(f)->State()), fake::Narrow(Play(f)->Trouble()).c_str()); }
	Title("end"); fake::Shutdown(); return End();
}
