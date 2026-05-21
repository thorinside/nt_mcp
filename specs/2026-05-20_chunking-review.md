# Chunking review: Disting NT code RAG

## Research notes

- Code RAG works best with structure-aware chunks at semantic boundaries: functions, classes/structs, parameter declarations, factories, and README/documentation blocks.
- Recent AST-based approaches (for example cAST-style recursive AST chunking) preserve syntactic units and only split/merge when chunks exceed size limits. That is a better fit than fixed token/page chunking for code.
- A PageIndex-style symbol map can be useful as an auxiliary navigation layer, but should not replace function-level chunks. For this index, the primary query need is "show me implementation code for X", so executable semantic chunks should stay primary.

## Current approach

The current index already follows the right shape for the corpus:

- full-file chunks for context retrieval
- C++ tree-sitter chunks for top-level functions, `_NT_parameter` arrays, `_NT_factory`, and algorithm structs
- Lua function chunks
- metadata extraction for callbacks, NT API calls, DSP techniques, and pattern tags

## Finding

The main issue was not the high-level chunking strategy. It was an implementation bug: tree-sitter reports byte offsets, but the chunker sliced a decoded Python string with those byte offsets. Any non-ASCII character earlier in the file shifted later chunks and caused corrupted snippets such as:

- `c void spectralFeaturesBegin...`
- `at processGrainSample...`
- `d scheduleGrains...`

## Change made

The chunker now slices the original UTF-8 bytes using tree-sitter byte offsets and decodes the node slice afterward. This preserves exact function boundaries even when comments contain Unicode punctuation.

## Recommendation

Keep the existing AST/function chunking strategy for now. Consider a PageIndex-style auxiliary `file_index`/symbol-map chunk only after measuring retrieval gaps; it would be useful for browsing, but could pollute semantic search results if mixed into the same default result set.
