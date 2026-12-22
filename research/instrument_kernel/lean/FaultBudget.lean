import Lean

namespace FaultBudget

def mismatch {A : Type} [DecidableEq A] (a b : A) : Nat :=
  if a = b then 0 else 1

def erased {A : Type} (r : Option A) : Nat :=
  match r with
  | none => 1
  | some _ => 0

def wrong {A : Type} [DecidableEq A] (a : A) (r : Option A) : Nat :=
  match r with
  | none => 0
  | some b => mismatch a b

theorem one_position {A : Type} [DecidableEq A] (x z : A) (r : Option A) :
    mismatch x z ≤ wrong x r + wrong z r + erased r := by
  cases r with
  | none =>
    by_cases h : x = z <;> simp [wrong, erased, mismatch, h]
  | some y =>
    by_cases hx : x = y
    · by_cases hz : z = y
      · have h : x = z := hx.trans hz.symm
        simp [wrong, erased, mismatch, hx, hz, h]
      · have h : x ≠ z := fun he => hz (he.symm.trans hx)
        have hyz : y ≠ z := fun hzy => hz hzy.symm
        simp [wrong, erased, mismatch, hx, hz, h, hyz]
    · by_cases hz : z = y
      · have h : x ≠ z := fun he => hx (he.trans hz)
        simp [wrong, erased, mismatch, hx, hz, h]
      · by_cases h : x = z <;> simp [wrong, erased, mismatch, hx, hz, h]

def dist {A : Type} [DecidableEq A] : List (A × A × Option A) → Nat
  | [] => 0
  | (x,z,_) :: xs => mismatch x z + dist xs

def leftWrong {A : Type} [DecidableEq A] : List (A × A × Option A) → Nat
  | [] => 0
  | (x,_,r) :: xs => wrong x r + leftWrong xs

def rightWrong {A : Type} [DecidableEq A] : List (A × A × Option A) → Nat
  | [] => 0
  | (_,z,r) :: xs => wrong z r + rightWrong xs

def erasures {A : Type} : List (A × A × Option A) → Nat
  | [] => 0
  | (_,_,r) :: xs => erased r + erasures xs

theorem distance_bound {A : Type} [DecidableEq A] (xs : List (A × A × Option A)) :
    dist xs ≤ leftWrong xs + rightWrong xs + erasures xs := by
  induction xs with
  | nil => simp [dist, leftWrong, rightWrong, erasures]
  | cons t ts ih =>
    rcases t with ⟨x,z,r⟩
    have h := one_position x z r
    simp only [dist,leftWrong,rightWrong,erasures]
    omega

theorem mixed_budget_excludes_pair {A : Type} [DecidableEq A]
    (xs : List (A × A × Option A)) (d e h : Nat)
    (hd : d ≤ dist xs) (hl : leftWrong xs ≤ e)
    (hr : rightWrong xs ≤ e) (he : erasures xs ≤ h)
    (radius : 2*e+h < d) : False := by
  have hu := distance_bound xs
  omega

theorem period_unknown_cardinality_radius {A : Type} [DecidableEq A]
    (xs : List (A × A × Option A)) (e h : Nat)
    (hd : 7 ≤ dist xs) (hl : leftWrong xs ≤ e)
    (hr : rightWrong xs ≤ e) (he : erasures xs ≤ h)
    (radius : 2*e+h ≤ 6) : False := by
  exact mixed_budget_excludes_pair xs 7 e h hd hl hr he (by omega)

theorem period_known_cardinality_radius {A : Type} [DecidableEq A]
    (xs : List (A × A × Option A)) (e h : Nat)
    (hd : 8 ≤ dist xs) (hl : leftWrong xs ≤ e)
    (hr : rightWrong xs ≤ e) (he : erasures xs ≤ h)
    (radius : 2*e+h ≤ 7) : False := by
  exact mixed_budget_excludes_pair xs 8 e h hd hl hr he (by omega)

end FaultBudget
