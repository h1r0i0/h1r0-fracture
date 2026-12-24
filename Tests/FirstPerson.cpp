#include "../Source/Fracture/Character/FirstPerson.h"

using namespace Fracture;
constexpr bool CheckMovement()
{
    FWeaponState Gun(30, 5, 25, 100);
    FControlInput Keys;
    Keys.Forward = Keys.Right = 1;
    Keys.Sprint = true;
    const auto Inspect = Gun.Begin(EWeaponAction::Inspect);
    const auto Run = ResolveControls(Keys, Gun);
    if (!Inspect || !Run.Sprinting || Gun.End(Inspect) || Gun.TryFire(0) ||
        Run.Forward < .707f || Run.Forward > .7072f || Run.Forward != Run.Right)
        return false;
    Keys.Aim = true;
    const auto Aim = ResolveControls(Keys, Gun);
    if (Aim.Sprinting || !Aim.Aiming || !Gun.TryFire(0)) return false;
    const auto Reload = Gun.Begin(EWeaponAction::Reload);
    if (!Reload || ResolveControls(Keys, Gun).Aiming) return false;
    Keys.Aim = false;
    if (!ResolveControls(Keys, Gun).Sprinting || Gun.CommitMagazine(Reload)) return false;
    Keys.Crouched = true;
    if (ResolveControls(Keys, Gun).MaxSpeedCm != 160 || !Gun.TryFire(100)) return false;
    Keys.Crouched = false;
    Keys.Grounded = false;
    if (ResolveControls(Keys, Gun).Sprinting) return false;
    Keys.Grounded = true;
    Keys.Walk = true;
    if (ResolveControls(Keys, Gun).MaxSpeedCm != 240) return false;
    Keys.Walk = false;
    Keys.Right = 0;
    for (float X = -1; X <= .5f; X += .25f)
    {
        Keys.Forward = X;
        const auto Move = ResolveControls(Keys, Gun);
        if (Move.Sprinting || Move.Forward != X) return false;
    }
    return true;
}

constexpr bool CheckView()
{
    FViewBlend View;
    FViewSettings S;
    S.Fov = 150;
    S.InvertY = true;
    S.Effects = 2;
    const auto Mid = View.Advance(S, true, .1f, 2, 2);
    if (Mid.Fov != 105 || Mid.YawDelta != -Mid.PitchDelta || Mid.Shake || Mid.Effects)
        return false;
    S.Profile = EViewProfile::Immersive;
    const auto Switch = View.Advance(S, true, 0, 2, 2);
    if (Switch.YawDelta != Mid.YawDelta || Switch.Fov != Mid.Fov ||
        Switch.Effects != 1 || Switch.Shake <= 0) return false;
    S.Shake = 0;
    const auto Zoom = View.Advance(S, true, .1f, 2, 2);
    if (Zoom.Fov != 90 || Zoom.Shake || Zoom.Blur || Zoom.YawDelta != 1.5f) return false;
    return View.Advance(S, false, .2f, 0, 0).Fov == 120;
}
static_assert(CheckMovement());
static_assert(CheckView());

constexpr bool CheckFrameRate(int Hz)
{
    FViewBlend View;
    FViewSettings Settings;
    Settings.Fov = 100;
    float Previous = 100;
    for (int Frame = 1; Frame <= Hz / 5; ++Frame)
    {
        if (Frame == Hz / 10)
            Settings.Profile = EViewProfile::Immersive;
        const auto Step = View.Advance(Settings, true, 1.f / Hz, 1, 0);
        if (Step.Fov > Previous || Step.Fov < 75 ||
            Step.YawDelta * 100.f != Step.Fov) return false;
        if (Frame == Hz / 10 && (Step.Fov < 87.49f || Step.Fov > 87.51f)) return false;
        Previous = Step.Fov;
    }
    return Previous < 75.01f;
}
static_assert(CheckFrameRate(30));
static_assert(CheckFrameRate(60));
static_assert(CheckFrameRate(120));
