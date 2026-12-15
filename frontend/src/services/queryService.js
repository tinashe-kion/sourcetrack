export async function askQuestion(question, sources) {
  await new Promise((r) => setTimeout(r, 700))

  const primarySource = sources[0] || {
    id: 'src_001',
    title: 'lecture-04-mcp-architecture.pdf',
  }
  const secondarySource = sources[1] || {
    id: 'src_002',
    title: 'agent-sdk-notes.md',
  }

  return {
    answer: `Based on your uploaded sources, the Model Context Protocol (MCP) separates tool execution from model reasoning by exposing structured tools and read-only resources over JSON-RPC [1]. When the Agent SDK receives a user query, it discovers available MCP tools at startup and iteratively invokes search_citations until it gathers verifiable source passages before synthesizing an answer [2].`,
    citations: [
      {
        id: 'cit_1',
        index: 1,
        source_id: primarySource.id,
        source_title: primarySource.title,
        location: 'Page 4 • Chunk #7',
        snippet:
          'MCP separates tool execution from model reasoning by exposing structured tools and read-only resources over JSON-RPC.',
        full_context:
          'In modern agentic architectures, tight coupling between prompts and external APIs creates brittle pipelines. MCP separates tool execution from model reasoning by exposing structured tools and read-only resources over JSON-RPC. This allows any compliant client to inspect schemas dynamically without hardcoding endpoints.',
      },
      {
        id: 'cit_2',
        index: 2,
        source_id: secondarySource.id,
        source_title: secondarySource.title,
        location: 'Section 3 • Chunk #11',
        snippet:
          'The Agent SDK discovers available MCP tools at startup and iteratively invokes search_citations until it gathers verifiable source passages.',
        full_context:
          'During initialization, the runtime connects to configured local or remote servers. The Agent SDK discovers available MCP tools at startup and iteratively invokes search_citations until it gathers verifiable source passages. Each passage retains its document ID and character offsets for downstream citation verification.',
      },
    ],
  }
}