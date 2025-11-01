import json, os, uuid, datetime
from loguru import logger
from pipecat.services.llm_service import FunctionCallParams

APPTS_PATH = os.path.join(os.path.dirname(__file__), "..", "appointments.jsonl")

async def schedule_expert_call_handler(params: FunctionCallParams):
    args = dict(params.arguments or {})
    record = {
        "id": str(uuid.uuid4()),
        "created_at": datetime.datetime.utcnow().isoformat(),
        "function": params.function_name,
        "tool_call_id": params.tool_call_id,
        "payload": args,
    }

    os.makedirs(os.path.dirname(APPTS_PATH), exist_ok=True)
    with open(APPTS_PATH, "a", encoding="utf-8") as f:
        f.write(json.dumps(record) + "\n")

    logger.info(f"[scheduleExpertCall] saved: {record['id']} -> {args}")

    await params.result_callback({
        "status": "scheduled_request_received",
        "appointment_id": record["id"],
        "human_followup_eta": "soon",
        "echo": args,
    })
