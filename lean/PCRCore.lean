namespace PCR

structure TransitionSystem (State : Type) where
  initial : State → Prop
  step : State → State → Prop
  bad : State → Prop

inductive Reach (system : TransitionSystem State) : State → Prop
  | init (state : State) (h : system.initial state) : Reach system state
  | step (source target : State) (h : Reach system source)
      (tr : system.step source target) : Reach system target

def Safe (system : TransitionSystem State) : Prop :=
  ∀ state, Reach system state → ¬ system.bad state

structure InductiveInvariant (system : TransitionSystem State)
    (invariant : State → Prop) where
  initial : ∀ state, system.initial state → invariant state
  step : ∀ source target, invariant source → system.step source target →
    invariant target
  excludes_bad : ∀ state, invariant state → ¬ system.bad state

theorem invariant_implies_safe
    (system : TransitionSystem State) (invariant : State → Prop)
    (proof : InductiveInvariant system invariant) : Safe system := by
  intro state reach
  have reachable_invariant : invariant state := by
    induction reach with
    | init reached h => exact proof.initial reached h
    | step source target _ hstep ih =>
        exact proof.step source target ih hstep
  exact proof.excludes_bad state reachable_invariant

structure Simulation (sourceSystem : TransitionSystem SourceState)
    (targetSystem : TransitionSystem TargetState)
    (relation : SourceState → TargetState → Prop) where
  initial : ∀ sourceState, sourceSystem.initial sourceState →
    ∃ targetState, targetSystem.initial targetState ∧
      relation sourceState targetState
  step : ∀ sourceState sourceState' targetState,
    relation sourceState targetState →
    sourceSystem.step sourceState sourceState' →
    ∃ targetState', targetSystem.step targetState targetState' ∧
      relation sourceState' targetState'
  bad : ∀ sourceState targetState, relation sourceState targetState →
    sourceSystem.bad sourceState → targetSystem.bad targetState

theorem simulation_tracks
    {source : TransitionSystem SourceState}
    {target : TransitionSystem TargetState}
    {relation : SourceState → TargetState → Prop}
    (proof : Simulation source target relation) :
    ∀ state, Reach source state →
      ∃ abstract, relation state abstract ∧ Reach target abstract := by
  intro state reach
  induction reach with
    | init reached h =>
      obtain ⟨abstract, initial, related⟩ := proof.initial reached h
      exact ⟨abstract, related, Reach.init abstract initial⟩
    | step source source' _ hstep ih =>
      obtain ⟨abstract, related, abstract_reach⟩ := ih
      obtain ⟨abstract', abstract_step, related'⟩ :=
        proof.step source source' abstract related hstep
      exact ⟨abstract', related', Reach.step abstract abstract' abstract_reach abstract_step⟩

theorem simulation_implies_safe
    {source : TransitionSystem SourceState}
    {target : TransitionSystem TargetState}
    {relation : SourceState → TargetState → Prop}
    (target_safe : Safe target)
    (proof : Simulation source target relation) : Safe source := by
  intro state reach bad_state
  obtain ⟨abstract, related, abstract_reach⟩ :=
    simulation_tracks proof state reach
  exact target_safe abstract abstract_reach
    (proof.bad state abstract related bad_state)

inductive BoundedReach (system : TransitionSystem State) : Nat → State → Prop
  | init (state : State) (h : system.initial state) :
    BoundedReach system 0 state
  | step (source target : State) (bound : Nat)
      (h : BoundedReach system bound source)
      (tr : system.step source target) :
    BoundedReach system (bound + 1) target

def NoBadWithin (system : TransitionSystem State) (bound : Nat) : Prop :=
  ∀ steps state, steps ≤ bound → BoundedReach system steps state →
    ¬ system.bad state

def CompletenessThreshold (system : TransitionSystem State) (bound : Nat) : Prop :=
  ∀ state, Reach system state →
    ∃ steps, steps ≤ bound ∧ BoundedReach system steps state

theorem completeness_threshold_implies_safe
    (system : TransitionSystem State) (bound : Nat)
    (no_bad : NoBadWithin system bound)
    (threshold : CompletenessThreshold system bound) : Safe system := by
  intro state reach
  obtain ⟨steps, within_bound, bounded_reach⟩ := threshold state reach
  exact no_bad steps state within_bound bounded_reach

structure WrappedSystem where
  carrier : Type
  system : TransitionSystem carrier

inductive PCRProof : WrappedSystem → Type 1
  | aiger {wrapped : WrappedSystem} {invariant}
      (proof : InductiveInvariant wrapped.system invariant) :
    PCRProof wrapped
  | simulation {source target : WrappedSystem}
      (relation : source.carrier → target.carrier → Prop)
      (child : PCRProof target)
      (proof : Simulation source.system target.system relation) :
    PCRProof source
  | promotionCT {wrapped : WrappedSystem} (bound : Nat)
      (no_bad : NoBadWithin wrapped.system bound)
      (threshold : CompletenessThreshold wrapped.system bound) :
    PCRProof wrapped

def SafeWrapped (wrapped : WrappedSystem) : Prop :=
  Safe wrapped.system

theorem PCRProof.safe (wrapped : WrappedSystem) (proof : PCRProof wrapped) :
    SafeWrapped wrapped := by
  induction proof with
  | aiger invariant_proof => exact invariant_implies_safe _ _ invariant_proof
  | simulation _ _ simulation_proof ih =>
      exact simulation_implies_safe ih simulation_proof
  | promotionCT bound no_bad threshold =>
      exact completeness_threshold_implies_safe _ bound no_bad threshold

end PCR

#print axioms PCR.PCRProof.safe
