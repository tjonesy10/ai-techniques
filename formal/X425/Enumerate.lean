import Analytics
def scopes : List (Option Scope) := [none, some .north, some .south]
def metrics : List Metric := [.units, .amount, .count]
def specs : List Spec := scopes.flatMap (fun s => metrics.map (fun m => ⟨s,m⟩))
def subsets : List Spec → List (List Spec)
  | [] => [[]]
  | x :: xs => let rest := subsets xs; rest ++ rest.map (fun ys => x :: ys)
def scopeName : Scope → String
  | .north => "north"
  | .south => "south"
def metricName : Metric → String
  | .units => "units"
  | .amount => "amount"
  | .count => "count"
def specName (s : Spec) : String :=
  (s.scope.map scopeName |>.getD "?") ++ ":" ++ metricName s.metric
def decisionName : Decision → String
  | .act s m r => s!"act\t{scopeName s}\t{metricName m}\t{r}"
  | .hold .conflict => "hold\tconflict"
  | .hold .missingScope => "hold\tmissing_scope"
  | .hold .missingSource => "hold\tmissing_source"
def main : IO Unit := do
  for xs in subsets specs do
    for src in ([none,some 1,some 2] : List (Option Nat)) do
      let input := (src.map toString |>.getD "?") ++ "\t" ++ String.intercalate "," (xs.map specName)
      IO.println (input ++ "\t" ++ decisionName (classify xs src))
