#include "../Source/Fracture/Missions/LostSignal.h"

namespace
{
using namespace Fracture;
using Event = ESignalEvent;
using Change = ESignalChange;
constexpr bool RouteVariants()
{
    for (unsigned Mask = 0; Mask < 16; ++Mask)
    {
        FLostSignal Mission;
        for (unsigned I = 0; I < 8; ++I)
        {
            const unsigned Zone = 1 + I / 2;
            const unsigned Id = Zone * 100 + 1 + I % 2;
            if (Mission.ObjectiveId() != Id || Mission.Zone() != Zone) return false;
            if (Mission.Apply(static_cast<Event>(Id+1)) != Change::Ignored) return false;
            if (I % 2 == 0 && (Mask & (1u << (Zone-1))))
            {
                const auto Note = static_cast<Event>(Zone*100+10);
                if (Mission.Apply(Note) != Change::Evidence ||
                    Mission.Apply(Note) != Change::Ignored) return false;
            }
            const auto Result = Mission.Apply(static_cast<Event>(Id));
            if (Result != (I == 7 ? Change::Completed :
                           I % 2 ? Change::Checkpoint : Change::Advanced)) return false;
            if (Mission.Apply(static_cast<Event>(Id)) != Change::Ignored) return false;
            const auto Save = Mission.Save();
            Mission = {};
            if (!Mission.Restore(Save) || Mission.Save().LastEvent != Id) return false;
        }
        if (!Mission.Complete() || Mission.ObjectiveId() || Mission.Save().Evidence != Mask)
            return false;
    }
    return true;
}
constexpr bool BadSave()
{
    FLostSignal Mission;
    Mission.Apply(Event::RelayA07);
    return !Mission.Restore({2,101,0}) && !Mission.Restore({1,999,0}) &&
           !Mission.Restore({1,101,2}) && Mission.ObjectiveId() == 102 &&
           Mission.Restore({}) && Mission.ObjectiveId() == 101;
}
static_assert(RouteVariants());
static_assert(BadSave());
}
