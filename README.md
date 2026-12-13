# ENC-TG-project-1


```sh
usage: python -m src -i FILE [-o FILE] [--csv DIR] [--node NAME]... [--start NAME]
                     [--matrix NAME [--power K] [--row LABEL]... [--col LABEL]... [--stat NAME]]

    -i, --input FILE    graph to analyze (required)
    -o, --output FILE   markdown report: diagram, properties, all matrices (default: out.md)
    --csv DIR           also write every matrix of the report to DIR/<matrix>.csv
    --node NAME         print the characteristics of node NAME (repeatable)
    --start NAME        start node, also prints the end nodes reachable from it
    --matrix NAME       print one matrix:
                            adjacency, signed, incidence, incident_edges, reachability,
                            length*, distance*, predecessor*    (* weighted graph only)
    --power K           raise the matrix to the K-th power first, K >= 0
                            (square numeric matrix only, adjacency^K also goes to the report)
    --row LABEL         print only this row (repeatable)
    --col LABEL         print only this column (repeatable)
    --stat NAME         sum | avg | min | max | nonzero of every selected row and column

rules:
    --power, --row, --col, --stat   need --matrix
    --stat                          needs --row or --col

examples:
    python -m src -i graph.txt
    python -m src -i graph.txt -o report.md --csv out/
    python -m src -i graph.txt --node A --node C --start A
    python -m src -i graph.txt --matrix distance --row A --stat max
    python -m src -i graph.txt --matrix adjacency --power 2 --row A --col F --stat nonzero
```
