# Disting NT Community RAG MCP Server Specification (superseded)

> Historical design document. The production service now uses a local SQLite
> FTS5/BM25 index and has no embedding or OpenAI API dependency.

## Overview

A public MCP (Model Context Protocol) server that aggregates and indexes community Disting NT plugin collections, providing vector-based semantic search for coding assistants to access proven implementations instead of hallucinating from documentation.

## Problem Statement

- LLMs struggle with Disting NT API usage due to limited training data
- Documentation exists but lacks working implementation patterns
- Community plugins are open-source but scattered across repositories
- Developers waste time reverse-engineering common patterns (MIDI handling, wavetable access, DSP techniques)

## Solution Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                    MCP Server                               │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐      │
│  │ Vector DB    │  │ Indexing     │  │ Query API    │      │
│  │ (embeddings) │  │ Pipeline     │  │ (semantic)   │      │
│  └──────────────┘  └──────────────┘  └──────────────┘      │
└─────────────────────────────────────────────────────────────┘
           ▲                    ▲                    ▲
           │                    │                    │
    ┌──────┴────────┐   ┌───────┴────────┐   ┌──────┴──────┐
    │ GitHub Repos  │   │ Community      │   │ Coding     │
    │ (plugin code) │   │ Collections    │   │ Assistants │
    └───────────────┘   └────────────────┘   └────────────┘
```

## Core Components

### 1. Indexing Pipeline

**Input Sources:**
- GitHub repositories (distingNT_API, community plugins)
- Community plugin collections (curated lists)
- Plugin documentation and READMEs

**Processing Steps:**
1. **Clone & Parse**: Extract C++ source files from repositories
2. **Chunk Strategy**: Split code into semantic units:
   - Function-level chunks (complete implementations)
   - API usage patterns (nt_add, nt_edit_parameter calls)
   - DSP blocks (filters, oscillators, envelopes)
   - Parameter definitions and mappings
3. **Embedding Generation**: Create vector embeddings for each chunk using code-aware model (e.g., CodeBERT, StarCoder)
4. **Metadata Tagging**: Annotate with:
   - Plugin name/version
   - API functions used
   - DSP techniques employed
   - Parameter count/types
   - Author/GUID

### 2. Vector Database Schema

```json
{
  "chunk_id": "uuid",
  "plugin_source": {
    "name": "nt_grids",
    "author": "thorinside",
    "guid": "ThGR",
    "version": "1.0"
  },
  "code_chunk": {
    "type": "function|api_usage|dsp_block|parameter",
    "content": "...",
    "language": "cpp"
  },
  "embedding": [float, float, ...], // 768-dim vector
  "metadata": {
    "api_functions": ["nt_add", "nt_edit_parameter"],
    "dsp_techniques": ["wavetable_interpolation", "mipmap_access"],
    "parameter_types": ["enum", "numeric", "mapping"],
    "lines_of_code": 45,
    "complexity_score": 0.72
  },
  "indexed_at": "timestamp"
}
```

### 3. Query Interface (MCP Tools)

**Tool: `search_plugins`**
```json
{
  "query": "how to implement wavetable interpolation",
  "top_k": 5,
  "filters": {
    "api_functions": ["nt_add"],
    "dsp_techniques": ["wavetable"]
  }
}
```

**Tool: `get_implementation`**
```json
{
  "chunk_id": "uuid",
  "include_context_lines": 10
}
```

**Tool: `list_patterns`**
```json
{
  "pattern_type": "midi_handling|wavetable_access|parameter_mapping",
  "limit": 20
}
```

## Use Cases & Query Examples

### Case 1: DSP Technique Search
**User Query**: "How do people implement chorus effects?"
**MCP Returns**: 
- Working chorus implementations from community plugins
- LFO modulation patterns used
- Delay line management strategies
- Parameter organization examples

### Case 2: API Usage Pattern
**User Query**: "Show me how to add algorithms with specifications"
**MCP Returns**:
```cpp
// Example from nt_enosc (NsEo)
nt_add({
    .name = "Oscillator",
    .guid = NT_MULTICHAR('N', 's', 'E', 'o'),
    .specifications = {2, 4} // 2 channels, 4 wavetables
});
```

### Case 3: Parameter Mapping Examples
**User Query**: "How to map parameters to MIDI CC"
**MCP Returns**:
- Multiple implementations with different approaches
- Symmetric vs asymmetric mapping examples
- Performance page assignment patterns

## Implementation Stack Recommendations

### Vector Database Options
1. **ChromaDB** - Simple, Python-native, good for prototyping
2. **Weaviate** - Production-ready, GraphQL API
3. **Pinecone** - Managed service, scalable
4. **Qdrant** - Open-source, high performance

### Embedding Models
- **CodeBERT** (Facebook) - Trained on code, good for C++
- **StarCoder** (BigCode) - 15B parameter model
- **Salesforce/codegen** - Code-specific embeddings

### MCP Server Framework
- Use existing MCP server libraries
- Expose tools as standard MCP endpoints
- Support streaming responses for large results

## Data Privacy & Licensing Considerations

**Plugin Authors:**
- Opt-out mechanism available
- Attribution always included in results
- Original repository links provided

**Licensing:**
- Respect individual plugin licenses (MIT, GPL, etc.)
- Index only public repositories
- No private code without explicit permission

## Performance Targets

- **Indexing**: Process 100 plugins/hour
- **Query Latency**: <500ms for semantic search
- **Result Relevance**: Top-3 results should be useful 90% of the time
- **Scale**: Support 10,000+ plugin chunks

## Future Enhancements

1. **Multi-language Support**: Extend to other Eurorack modules (VCV Rack, etc.)
2. **Collaborative Learning**: Allow users to upvote helpful implementations
3. **Pattern Detection**: Automatically identify common patterns across plugins
4. **Code Generation**: Generate starter code based on similar implementations
5. **API Version Tracking**: Handle API changes across versions

## Getting Started (MVP)

1. **Week 1-2**: Set up indexing pipeline for top 50 community plugins
2. **Week 3-4**: Build vector DB with embeddings and basic search
3. **Week 5-6**: Create MCP server with query tools
4. **Week 7-8**: Test with coding assistants, refine relevance

## Success Metrics

- Developers find working examples in <10 seconds
- Reduced time spent reverse-engineering common patterns
- Higher quality code suggestions from LLMs
- Community adoption (plugins indexed, queries served)

---

**Status**: Specification Draft  
**Version**: 0.1  
**Author**: Neal Sanche / Thorinside  
**Date**: March 9, 2026
