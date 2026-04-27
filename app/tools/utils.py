import json
from functools import wraps
import inspect


def tool(func):
    hints = func.__annotations__
    doc = func.__doc__ or ""
    
    lines = [l.strip() for l in doc.splitlines()]
    description = lines[0] if lines else ""
    
    param_docs = {}
    for line in lines:
        if line.startswith(":param "):
            parts = line[7:].split(":", 1)
            if len(parts) == 2:
                param_docs[parts[0].strip()] = parts[1].strip()

    properties = {}
    required = []
    for param_name, param in inspect.signature(func).parameters.items():
        prop = {"type": "string"}
        if param_name in param_docs:
            prop["description"] = param_docs[param_name]
        properties[param_name] = prop
        if param.default is inspect.Parameter.empty:
            required.append(param_name)

    func.schema = {
        "type": "function",
        "function": {
            "name": func.__name__,
            "description": description,
            "parameters": {
                "type": "object",
                "properties": properties,
                "required": required,
            },
        },
    }
    func.name = func.__name__

    @wraps(func)
    def wrapper(*args, **kwargs):
        return func(*args, **kwargs)

    wrapper.schema = func.schema
    wrapper.name = func.name
    return wrapper