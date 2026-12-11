# Regression after changing existing code

Read this when a task changes existing code (readability refactor, removed checks, restored general form). New code from scratch needs only the validation target named in the plan.

## Every change

- Comment- or layout-only change: confirm from the diff that no executable code changed (for Python, `ast.dump` of old and new parse trees is identical).
- Any change to executable code: save the old source, old numerical outputs and their settings first, without overwriting; rerun under the same settings and report the measured difference (max_abs_error, dtype, number and location of mismatching entries).
- A readability refactor, including removing defensive checks, may change only the failure path: the normal path must be bit-identical before the new code replaces the old.
- A run that succeeds, or code that looks clearer, is not proof of numerical correctness. Distinguish software regression, numerical accuracy, scientific validity and equivalence with an external reference.

## General-form recovery

When an implementation that omitted terms (a special case) is restored to the general form:

1. Save the old source, old numerical outputs and settings first; do not overwrite them.
2. Compare old and new under the original parameters, layer by layer, from the raw quantity through every intermediate quantity to the final output (the project's instructions may list the layers).
3. If the old code omitted a common factor, restore that factor to the old values before comparing raw quantities — never compare two different quantities.
4. Report max_abs_error, dtype, and the number and location of pointwise mismatches.
5. If a sign changes near zero only through floating-point differences, report the old and new values and their magnitude; never change a threshold, tolerance or mask to hide it.
6. Replaying old trained weights proves training regression only when training inputs, initialization, seed and update order are all identical; otherwise scoped retraining evidence is needed.
7. Passing regression does not by itself prove physical validity.
