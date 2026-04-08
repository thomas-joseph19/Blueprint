"""
Script decorator for Quant Charts

This module provides the @script decorator for creating generic Python scripts.
"""

from typing import Any, Dict, Optional
from .inputs import InputParameter


class ScriptMetadata:
    """
    Metadata for a generic script
    """

    def __init__(
        self,
        name: str,
        description: str = "",
        version: str = "1.0.0",
    ):
        self.name = name
        self.description = description
        self.version = version
        self.script_type = "script"  # Used for file type detection


def script(
    name: str,
    description: str = "",
    version: str = "1.0.0",
):
    """
    Decorator to mark a class as a generic script

    Args:
        name: Display name of the script
        description: Description of what the script does
        version: Version string

    Example:
        ```python
        from quant_charts import script, input

        @script(
            name="Data Exporter",
            description="Export chart data to CSV",
        )
        class DataExporter:
            filename = input.string(default="export.csv", label="Filename")

            def run(self, df):
                df.to_csv(self.filename)
                print(f"Data exported to {self.filename}")
        ```
    """

    def decorator(cls):
        # Store metadata on the class
        metadata = ScriptMetadata(name, description, version)

        # Initialize parameters list on metadata
        metadata.parameters = []

        # Introspect class attributes to find input parameters
        for attr_name in dir(cls):
            if attr_name.startswith("_"):
                continue

            attr = getattr(cls, attr_name)
            if isinstance(attr, InputParameter):
                param_data = {
                    "name": attr_name,
                    "type": attr.type,
                    "default": attr.default.value if hasattr(attr.default, 'value') else attr.default,
                    "label": attr.label,
                }

                # Only include tooltip if it's not None (avoid JSON null)
                if attr.tooltip is not None:
                    param_data["tooltip"] = attr.tooltip

                # Add type-specific fields
                if hasattr(attr, "min") and attr.min is not None:
                    param_data["min"] = attr.min
                if hasattr(attr, "max") and attr.max is not None:
                    param_data["max"] = attr.max
                if hasattr(attr, "step"):
                    param_data["step"] = attr.step
                if hasattr(attr, "options") and attr.options is not None:
                    param_data["options"] = [
                        opt.value if hasattr(opt, 'value') else opt
                        for opt in attr.options
                    ]

                metadata.parameters.append(param_data)

        # Store metadata on class
        cls._script_metadata = metadata

        # Store original init
        original_init = cls.__init__ if hasattr(cls, '__init__') else None

        # Create new __init__ that accepts parameters
        def new_init(self, **params):
            import copy

            # Set parameter values from params dict
            for attr_name in dir(cls):
                if attr_name.startswith("_"):
                    continue
                attr = getattr(cls, attr_name)
                if isinstance(attr, InputParameter):
                    # Create instance-specific copy of the input parameter
                    param_copy = copy.copy(attr)

                    # Update value if provided in params
                    if attr_name in params:
                        param_copy.set_value(params[attr_name])

                    setattr(self, attr_name, param_copy)

            # Call original init if it exists
            if original_init:
                original_init(self)

        cls.__init__ = new_init

        # Wrap the run method to handle parameter resolution
        if hasattr(cls, 'run'):
            original_run = cls.run

            def wrapped_run(self, df=None):
                # Get input parameter values as simple dict
                params = {}
                for attr_name in dir(self):
                    if attr_name.startswith("_"):
                        continue
                    attr = getattr(self, attr_name)
                    if isinstance(attr, InputParameter):
                        value = attr.get_value()
                        # Convert Source enum to string
                        if hasattr(value, 'value'):
                            value = value.value
                        params[attr_name] = value

                # Set instance attributes to parameter values for easy access
                for param_name, param_value in params.items():
                    setattr(self, param_name, param_value)

                # Call original run
                return original_run(self, df)

            cls.run = wrapped_run

        return cls

    return decorator


def get_script_metadata(script_class) -> Optional[Dict[str, Any]]:
    """
    Extract metadata from a script class

    Args:
        script_class: The script class decorated with @script

    Returns:
        Dictionary containing metadata
    """
    if not hasattr(script_class, '_script_metadata'):
        return None

    metadata = script_class._script_metadata

    return {
        "name": metadata.name,
        "description": metadata.description,
        "version": metadata.version,
        "script_type": metadata.script_type,
        "parameters": getattr(metadata, 'parameters', []),
    }
