theorem swap (P Q : Prop)
    (h : P ∧ Q) : Q ∧ P := by
  constructor
  · exact h.right
  · exact h.left
