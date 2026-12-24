#pragma once

namespace Fracture
{
// Persistent IDs. Never renumber when adding optional interactions.
enum class ESignalEvent : unsigned
{
    RelayA07 = 101, TraceCarrier = 102, TransferPower = 201, RideLift = 202,
    SealAirlock = 301, CompareRecordings = 302, GroundField = 401, OpenShield = 402,
    PharmacyNote = 110, DispatchLog = 210, LabMemo = 310, TrialTape = 410
};
enum class ESignalChange { Ignored, Evidence, Advanced, Checkpoint, Completed };

struct FSignalSave
{
    unsigned Version = 1;
    unsigned LastEvent = 0;
    unsigned Evidence = 0;
};

class FLostSignal
{
    using Event = ESignalEvent;
    static constexpr Event Route[] = {
        Event::RelayA07, Event::TraceCarrier, Event::TransferPower, Event::RideLift,
        Event::SealAirlock, Event::CompareRecordings, Event::GroundField, Event::OpenShield};
    static constexpr Event Notes[] = {
        Event::PharmacyNote, Event::DispatchLog, Event::LabMemo, Event::TrialTape};
    unsigned Step = 0;
    unsigned Found = 0;
public:
    constexpr bool Complete() const { return Step == 8; }
    constexpr unsigned Zone() const { return Complete() ? 4 : 1 + Step / 2; }
    constexpr unsigned ObjectiveId() const
    {
        return Complete() ? 0 : static_cast<unsigned>(Route[Step]);
    }
    constexpr ESignalChange Apply(Event Id)
    {
        if (Complete()) return ESignalChange::Ignored;
        if (Id == Route[Step])
        {
            ++Step;
            if (Complete()) return ESignalChange::Completed;
            return Step % 2 ? ESignalChange::Advanced : ESignalChange::Checkpoint;
        }
        const unsigned Bit = 1u << (Zone() - 1);
        if (Id != Notes[Zone() - 1] || (Found & Bit)) return ESignalChange::Ignored;
        Found |= Bit;
        return ESignalChange::Evidence;
    }
    constexpr FSignalSave Save() const
    {
        return {1, Step ? static_cast<unsigned>(Route[Step-1]) : 0, Found};
    }
    constexpr bool Restore(FSignalSave Input)
    {
        if (Input.Version != 1) return false;
        FLostSignal Candidate;
        if (Input.LastEvent)
        {
            while (!Candidate.Complete() && Candidate.ObjectiveId() != Input.LastEvent)
                ++Candidate.Step;
            if (Candidate.Complete()) return false;
            ++Candidate.Step;
        }
        if (Input.Evidence >= (1u << Candidate.Zone())) return false;
        Candidate.Found = Input.Evidence;
        *this = Candidate;
        return true;
    }
};
}
