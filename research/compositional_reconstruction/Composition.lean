import Lean

namespace CompositionalReconstruction

def Determines {X Y Z : Type} (A : X → Y) (T : X → Z) : Prop :=
  ∀ x y, A x = A y → T x = T y

theorem transitive {X Y Z W : Type} {A : X → Y} {T : X → Z} {U : X → W}
    (h : Determines A T) (k : Determines T U) : Determines A U :=
  fun x y eq => k x y (h x y eq)

theorem pullback {X Y Z W : Type} (f : W → X) {A : X → Y} {T : X → Z}
    (h : Determines A T) : Determines (A ∘ f) (T ∘ f) :=
  fun x y eq => h (f x) (f y) eq

theorem paired_refinement {X Y Z W : Type} {A : X → Y} {T : X → Z} (B : X → W)
    (h : Determines A T) : Determines (fun x => (A x, B x)) T := by
  intro x y eq
  exact h x y (congrArg Prod.fst eq)

theorem factor_through {X Y Z : Type} (A : X → Y) (f : Y → Z) :
    Determines A (f ∘ A) := by
  intro x y eq
  exact congrArg f eq

theorem downstream_obstruction {X Y Z : Type} {A : X → Y} {T : X → Z}
    (x y : X) (h : A x = A y) (hne : T x ≠ T y) : ¬ Determines A T :=
  fun d => hne (d x y h)

theorem signature_transport {X I V Z : Type} (obs : X → I → V) (target : X → Z)
    (x y : X) (h : (target x, obs x) = (target y, obs y)) :
    target x = target y ∧ ∀ i, obs x i = obs y i := by
  constructor
  · exact congrArg Prod.fst h
  · intro i
    exact congrFun (congrArg Prod.snd h) i

def drive {S I V : Type} (next : S → I) (update : S → V → S) (word : I → V) :
    Nat → S → S
  | 0, s => s
  | n+1, s => drive next update word n (update s (word (next s)))

theorem fixed_word_adaptive {S I V : Type} (next : S → I) (update : S → V → S)
    (w₁ w₂ : I → V) (h : ∀ i, w₁ i = w₂ i) (n : Nat) (s : S) :
    drive next update w₁ n s = drive next update w₂ n s := by
  induction n generalizing s with
  | zero => rfl
  | succ n ih =>
    simp only [drive]
    rw [h (next s)]
    exact ih _

theorem common_word_obstruction {X I V Z : Type}
    (admissible : X → (I → V) → Prop) (target : X → Z)
    (x y : X) (word : I → V) (hx : admissible x word) (hy : admissible y word)
    (hne : target x ≠ target y) :
    ¬ ∃ D : (I → V) → Z, ∀ x w, admissible x w → D w = target x := by
  intro h
  obtain ⟨D, good⟩ := h
  exact hne ((good x word hx).symm.trans (good y word hy))

theorem common_received_word {X I V : Type} (obs : X → I → V)
    (x y : X) (E B C : I → Prop)
    (cover : ∀ i, obs x i ≠ obs y i → E i ∨ B i ∨ C i) :
    ∃ r : I → Option V,
      (∀ i, E i → r i = none) ∧
      (∀ i, ¬ E i → ¬ B i → r i = some (obs x i)) ∧
      (∀ i, ¬ E i → ¬ C i → r i = some (obs y i)) := by
  classical
  refine ⟨fun i => if E i then none else if B i then some (obs y i) else some (obs x i), ?_, ?_, ?_⟩
  · intro i he
    simp [he]
  · intro i he hb
    simp [he, hb]
  · intro i he hc
    by_cases hb : B i
    · simp [he, hb]
    · have same : obs x i = obs y i := by
        apply Classical.byContradiction
        intro h
        rcases cover i h with he' | hb' | hc'
        · exact he he'
        · exact hb hb'
        · exact hc hc'
      simp [he, hb, same]

def mismatches {V : Type} [DecidableEq V] (truth : V) (reading : Option V) : Nat :=
  match reading with
  | none => 0
  | some v => if v = truth then 0 else 1

theorem budget_update {V : Type} [DecidableEq V] (truth : V) (reading : Option V)
    (used budget : Nat) :
    used + mismatches truth reading ≤ budget ↔
      used ≤ budget ∧ mismatches truth reading ≤ budget - used := by
  omega

end CompositionalReconstruction
