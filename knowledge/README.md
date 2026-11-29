# Knowledge maps

This folder holds the project's knowledge maps: its taxonomy, ontology and GraphRAG pages, as published on claude.ai by the
sessions that work on the project.

- `*.html`: the pages, exactly as published (open one in a browser).
- `maps.json`: the manifest Orchestra reads (XenHub `orchestra/`): for each map its source artifact, the session that owns
  it, when it was published, the commit it describes, a checksum, and an extract (taxonomy terms, ontology classes and
  relations, GraphRAG steps and techniques, named entities).

Orchestra keeps this folder in step with the artifacts: when a map is republished it copies the new page here, and when the
code moves on past the commit a map describes it asks the owning session to redraw it. It writes on the branch
`orchestra/knowledge`; the owner merges that branch. Do not edit the pages by hand: change the artifact and let Orchestra
copy it.
