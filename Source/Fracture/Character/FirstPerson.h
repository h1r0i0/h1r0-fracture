#pragma once

#include "../Weapons/WeaponState.h"

namespace Fracture
{
enum class EViewProfile { Classic, Immersive };

struct FControlInput
{
    float Forward = 0, Right = 0;
    bool Walk = false, Sprint = false, Aim = false;
    // Actual capsule and floor state, not raw key presses.
    bool Crouched = false, Grounded = true;
};

struct FViewSettings
{
    EViewProfile Profile = EViewProfile::Classic;
    float Fov = 95, Sensitivity = 1, Shake = .35f, Blur = 0, Effects = 0;
    bool InvertY = false;
};

struct FControlFrame
{
    float Forward, Right, MaxSpeedCm;
    bool Aiming, Sprinting;
};

constexpr float LimitValue(float Value, float Low, float High)
{
    return !(Value >= Low) ? Low : Value > High ? High : Value;
}

// Resolve before dispatching fire. Keep partial stick input below unit length.
constexpr FControlFrame ResolveControls(FControlInput Input, FWeaponState& Weapon)
{
    float X = LimitValue(Input.Forward, -1, 1);
    float Y = LimitValue(Input.Right, -1, 1);
    const float LengthSquared = X*X + Y*Y;
    if (LengthSquared > 1)
    {
        float Length = LengthSquared;
        for (int Step = 0; Step < 4; ++Step)
            Length = .5f * (Length + LengthSquared / Length);
        X /= Length;
        Y /= Length;
    }
    const bool Sprint = Input.Sprint && X > .5f && Input.Grounded &&
                        !Input.Crouched && !Input.Aim && !Input.Walk;
    Weapon.SetSprinting(Sprint);
    const bool Aim = Input.Aim && Weapon.Action() == EWeaponAction::Ready;
    const float Speed = Input.Crouched ? 160.f : Aim ? 200.f :
                        Input.Walk ? 240.f : Sprint ? 650.f : 420.f;
    return {X, Y, Speed, Aim, Sprint};
}

struct FViewFrame
{
    float Fov, YawDelta, PitchDelta, Shake, Blur, Effects;
};

class FViewBlend
{
    float AimWeight = 0;
public:
    // Mouse values are deltas, independent of frame duration. Cosmetic
    // effects never change the gameplay aim vector.
    constexpr FViewFrame Advance(const FViewSettings& Settings, bool Aiming,
                                 float Seconds, float MouseX, float MouseY)
    {
        const float Step = LimitValue(Seconds, 0, .2f) * 5.f;
        AimWeight = LimitValue(AimWeight + (Aiming ? Step : -Step), 0, 1);
        const float Smooth = AimWeight * AimWeight * (3 - 2 * AimWeight);
        const float Zoom = 1 - .25f * Smooth;
        const float Gain = LimitValue(Settings.Sensitivity, .05f, 5) * Zoom;
        const bool Immersive = Settings.Profile == EViewProfile::Immersive;
        return {LimitValue(Settings.Fov, 70, 120) * Zoom,
                MouseX * Gain, MouseY * Gain * (Settings.InvertY ? -1 : 1),
                Immersive ? LimitValue(Settings.Shake, 0, 1) * (1 - .8f * Smooth) : 0,
                LimitValue(Settings.Blur, 0, 1),
                Immersive ? LimitValue(Settings.Effects, 0, 1) : 0};
    }
};
}
