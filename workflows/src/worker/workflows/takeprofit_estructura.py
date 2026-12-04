"""Workflow que crea, valida y guarda el indicador Indie de estructura JUP en TakeProfit.

Único cliente autorizado de charts según la doctrina del repo. El conector
`charting_f52e` expone las herramientas Charting_*; las credenciales OAuth del
usuario se resuelven en runtime porque el workflow corre on_behalf_of.
"""

import json

import mistralai.workflows as workflows
from mistralai.workflows import Depends
from mistralai.workflows.plugins.mistralai.connectors import (
    ConnectorClient,
    connector,
    uses_connectors,
)
from pydantic import BaseModel

charting = connector("charting_f52e")

INDIE_SCRIPT = """# indie:lang_version = 5
from indie import indicator, param, plot, color, format
from indie.algorithms import Highest, Lowest, SinceHighest, SinceLowest


@indicator('JUP Estructura', overlay_main_pane=True, format=format.PRICE)
@param.int('lookback', default=96, min=10, max=500)
@plot.line(color=color.RED, title='Max estructural')
@plot.line(color=color.GREEN, title='Min estructural')
@plot.line(color=color.GRAY, title='Punto medio')
@plot.data(title='Barras desde max')
@plot.data(title='Barras desde min')
@plot.data(title='Rango pct')
def Main(self, lookback):
    hh = Highest.new(self.high, lookback)[0]
    ll = Lowest.new(self.low, lookback)[0]
    mid = (hh + ll) / 2
    bh = SinceHighest.new(self.high, lookback)[0]
    bl = SinceLowest.new(self.low, lookback)[0]
    rng = (hh - ll) / ll * 100
    return hh, ll, mid, bh, bl, rng
"""

TOOL_NAMES = (
    "Charting_CreateScript",
    "Charting_WriteScript",
    "Charting_ValidateScript",
    "Charting_SaveScript",
    "Charting_RunBacktest",
    "Charting_GetBacktestReport",
)


def _payload(result) -> dict:
    try:
        return json.loads(result["content"][0]["text"])
    except Exception:
        return result


class TpInput(BaseModel):
    mode: str = "probe"
    validate_args: dict | None = None
    save_title: str = "JUP Estructura"


@workflows.activity()
async def probe_tools(charting: ConnectorClient = Depends(charting)) -> dict:
    async with charting.mcp_client() as mcp:
        tools = await mcp.list_tools()
    return {
        tool.name: tool.inputSchema
        for tool in tools.tools
        if tool.name in TOOL_NAMES
    }


@workflows.activity()
async def create_script(charting: ConnectorClient = Depends(charting)) -> dict:
    result = await charting.call_tool(
        "Charting_CreateScript",
        {"content": INDIE_SCRIPT, "ephemeral": True},
    )
    return _payload(result)


@workflows.activity()
async def validate_script(
    charting: ConnectorClient = Depends(charting),
    script_id: str = "",
    validate_args: dict | None = None,
) -> dict:
    args = {"script_id": script_id}
    if validate_args:
        args.update(validate_args)
    result = await charting.call_tool("Charting_ValidateScript", args)
    return _payload(result)


@workflows.activity()
async def save_script(
    charting: ConnectorClient = Depends(charting),
    script_id: str = "",
    title: str = "JUP Estructura",
) -> dict:
    result = await charting.call_tool(
        "Charting_SaveScript",
        {"script_id": script_id, "title": title},
    )
    return _payload(result)


@workflows.workflow.define(name="takeprofit-jup-estructura", on_behalf_of=True)
@uses_connectors(charting)
class TakeProfitJupEstructuraWorkflow:
    @workflows.workflow.entrypoint
    async def run(self, params: TpInput) -> dict:
        if params.mode == "probe":
            return await probe_tools()
        created = await create_script()
        script_id = created.get("script_id", "")
        validated = await validate_script(
            script_id=script_id, validate_args=params.validate_args
        )
        out = {"script_id": script_id, "created": created, "validated": validated}
        if params.mode == "save":
            out["saved"] = await save_script(
                script_id=script_id, title=params.save_title
            )
        return out
