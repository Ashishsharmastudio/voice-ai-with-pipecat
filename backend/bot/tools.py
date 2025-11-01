TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "scheduleExpertCall",
            "description": "Book a follow-up call with a Miles Education CPA expert.",
            "parameters": {
                "type": "object",
                "properties": {
                    "name": {"type": "string", "description": "User name"},
                    "phone": {"type": "string", "description": "Phone with country code if known"},
                    "email": {"type": "string", "description": "Email address"},
                    "preferred_time": {"type": "string", "description": "User's preferred time and date (free text)"},
                    "timezone": {"type": "string", "description": "User timezone", "default": "Asia/Kolkata"},
                    "notes": {"type": "string", "description": "Any extra context"}
                },
                "required": []
            }
        }
    }
]
