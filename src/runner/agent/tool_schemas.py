CLAUDE_TOOL_SCHEMAS = [
    {
        "name": "read_file",
        "description": "Read a UTF-8 text file from the sandboxed repository",
        "input_schema": {
            "type": "object",
            "properties": {"path": {"type": "string", "description": "Relative path from repository root"}},
            "required": ["path"],
            "additionalProperties": False,
        },
    },
    {
        "name": "write_file",
        "description": "Write full UTF-8 text content to a file in the sandboxed repository",
        "input_schema": {
            "type": "object",
            "properties": {
                "path": {"type": "string", "description": "Relative path from repository root"},
                "content": {"type": "string", "description": "Full replacement content for the target file"},
            },
            "required": ["path", "content"],
            "additionalProperties": False,
        },
    },
    {
        "name": "run_command",
        "description": "Run a whitelisted dotnet command inside the sandbox (5 minute timeout)",
        "input_schema": {
            "type": "object",
            "properties": {
                "cmd": {
                    "type": "string",
                    "description": "One whitelisted command: dotnet build|test|format|list package|add package|remove package",
                }
            },
            "required": ["cmd"],
            "additionalProperties": False,
        },
    },
    {
        "name": "list_files",
        "description": "List files/directories beneath a repository directory",
        "input_schema": {
            "type": "object",
            "properties": {"directory": {"type": "string", "description": "Relative directory path from repository root"}},
            "required": ["directory"],
            "additionalProperties": False,
        },
    },
]
