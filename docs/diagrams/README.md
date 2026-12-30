# Diagrams

The `.svg` files are what the documentation shows. Each has its Mermaid source next to it as `.mmd`, except `reservation-states.svg`, which is drawn by hand.

To change a diagram, edit the `.mmd` file, render it with [Mermaid Live Editor](https://mermaid.live) or the Mermaid CLI, and replace the `.svg`. Render with `htmlLabels: false`, so the labels are plain SVG text and show up in every viewer.

[Proof audit](proof-audit.mmd) follows the last-seat rule and the separate
HTTP response test into the SBOP. [LeanCIL](dotnet-leancil.mmd) illustrates
a proposed .NET port. Both use plain SVG labels. The rendered versions are
[proof-audit.svg](proof-audit.svg) and [dotnet-leancil.svg](dotnet-leancil.svg).
