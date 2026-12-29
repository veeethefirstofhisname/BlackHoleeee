// One living person: takes what the rules say of somebody (gl::Drawn with its Life), lets the evaluator of the rules (core/gl_body.h) find out where every bone is now, and writes places and turns into the bones of the
// figure /Game/World/People/SK_<who>. What joins the two sides are only the names of the bones (tool/PEOPLE.md, section 2) and the rest pose, which is read from the mesh: nothing depends on how somebody has laid the axes
// of the bones, and bones that the evaluator does not know keep their rest pose and follow their parent.
#pragma once

#include "CoreMinimal.h"
#include "Templates/UniquePtr.h"

class UPoseableMeshComponent;
namespace gl { struct Drawn; struct Pose; struct Valley; struct View; }

/// what all living people share: the recorded movements (data/moves.bin) and what is known of everybody (data/people.json)
class FGlCrowd
{
public:
	FGlCrowd();
	~FGlCrowd();
	/// reads both files; once is enough. What is missing stands in the log: without the first the movements are made by formula, and who is not in the second gets his size from his figure
	void Read();

private:
	friend class FGlPerson;
	struct FBook;
	TUniquePtr<FBook> Book;
};

class FGlPerson
{
public:
	/// Part has its mesh and is registered, and lives longer than this. Key: that of the rules, so the same person breathes, blinks and shifts the weight in the same way on every computer
	FGlPerson(const FGlCrowd& Crowd, const FString& Who, UPoseableMeshComponent& Part, uint64 Key);
	~FGlPerson();

	/// Once for every picture, as soon as the part has its place. Seconds: 0 while the clock of the rules stands still. Ground: null as long as the valley is not read.
	/// Near the eye the bones move in every picture, farther away less often; the own body always, because its shadow lies before one's feet
	void Show(const gl::Drawn& Now, const gl::View& Eye, const gl::Valley* Ground, double Seconds);
	/// where a thing in the hands of this person is drawn that rides on his head or his chest (Drawn::with), with the bones as Show has just left them. Me: what the rules say of the person
	gl::Pose Held(const gl::Drawn& Thing, const gl::Drawn& Me) const;
	/// false: this mesh has not the bones of our people, so it only stands there. The log says it
	bool IsAlive() const;
	/// What one sees of oneself: the same figure once more, whose head and neck are drawn together into a point, so the camera can stand where the eyes are. It follows every bone, and is only seen while the camera really is
	/// at the eyes of this body (not while it is still on its way into a seat, or up at the lookout for the last picture). It lives longer than this; null: no longer
	void Mirror(UPoseableMeshComponent* Headless);

private:
	struct FBody;
	TUniquePtr<FBody> Body;
};
