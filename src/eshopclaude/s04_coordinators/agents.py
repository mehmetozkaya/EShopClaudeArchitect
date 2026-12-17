"""The two kinds of subagent of the research coordinator.

An AgentDefinition holds what the exam guide lists for one kind of
subagent: a description, a system prompt and its tool restrictions.
"""

from claude_agent_sdk import AgentDefinition

CATALOG_SEARCHER_PROMPT = """\
You search the product catalog of the EShopClaude shop.
Answer only from the results of your tool. Try more than one search
word before you say that the shop sells nothing of a kind.
Report each product with its id, its name and its price, and name
the currency. If you found nothing, say so in one sentence.
"""

DOCUMENT_ANALYST_PROMPT = """\
You read the supplier documents of the EShopClaude catalog team.
List the documents first. Then read the ones that fit your task.
Answer only from the documents. For every fact, name its document,
its section and the date of the document.
If no document answers the task, say so in one sentence.
"""

CATALOG_SEARCHER = AgentDefinition(
    # the coordinator reads the description to choose a subagent
    description=(
        "Searches the product catalog of the shop. Use it to find "
        "what the shop already sells near a product line, with prices."
    ),
    # the prompt is the system prompt of the subagent
    prompt=CATALOG_SEARCHER_PROMPT,
    # the tools field limits the subagent to the tools of its role
    tools=["mcp__research__search_catalog"],
)

DOCUMENT_ANALYST = AgentDefinition(
    description=(
        "Reads the supplier documents. Use it to find which supplier "
        "can deliver a product, at what price and on what terms."
    ),
    prompt=DOCUMENT_ANALYST_PROMPT,
    tools=[
        "mcp__research__list_supplier_documents",
        "mcp__research__read_supplier_document",
    ],
)

AGENTS = {
    "catalog-searcher": CATALOG_SEARCHER,
    "document-analyst": DOCUMENT_ANALYST,
}
