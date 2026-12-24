#pragma once

#include "../Weapons/WeaponState.h"

namespace Fracture
{
// Primitive hit points for the range. Health owns the decision to accept a
// hit, so a second damage event cannot emit a second death.
enum class EDamageResult { Ignored, Wounded, Killed };

class FHitPoints
{
    int Remaining;
public:
    constexpr explicit FHitPoints(int Initial) : Remaining(Initial > 0 ? Initial : 0) {}
    constexpr int Value() const { return Remaining; }
    constexpr bool Alive() const { return Remaining > 0; }
    constexpr EDamageResult Apply(int Damage)
    {
        if (!Alive() || Damage <= 0)
            return EDamageResult::Ignored;
        Remaining = Damage >= Remaining ? 0 : Remaining - Damage;
        return Alive() ? EDamageResult::Wounded : EDamageResult::Killed;
    }
};

enum class EShotResult { Rejected, Miss, Obstructed, Hit, Kill };

// TraceToAim must execute both queries now: eye to aim point, then muzzle
// to that point. Only a confirmed hit from the muzzle can apply damage.
enum class ETraceResult { ClearMiss, Blocked, Target };

template<class TTrace>
constexpr EShotResult FireAt(long long NowMs, FWeaponState& Weapon,
                             const FHitPoints& Shooter, FHitPoints& Target,
                             int Damage, TTrace TraceToAim)
{
    if (!Shooter.Alive() || Damage <= 0 || &Shooter == &Target || !Weapon.TryFire(NowMs))
        return EShotResult::Rejected;
    switch (TraceToAim())
    {
        case ETraceResult::Blocked: return EShotResult::Obstructed;
        case ETraceResult::Target: break;
        default: return EShotResult::Miss;
    }
    const auto Result = Target.Apply(Damage);
    if (Result == EDamageResult::Killed)
        return EShotResult::Kill;
    if (Result == EDamageResult::Wounded)
        return EShotResult::Hit;
    return EShotResult::Miss;
}
}
