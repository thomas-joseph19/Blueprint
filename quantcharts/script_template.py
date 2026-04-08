"""
{FILENAME}
Created: {TIMESTAMP}

{DESCRIPTION}
"""

from quant_charts import script, input


@script(
    name="{NAME}",
    description="Enter description here",
)
class {CLASS_NAME}:
    """
    Your generic script class

    Use scripts for data processing, analysis, exports, or any custom logic
    that doesn't fit the indicator or strategy paradigm.
    """

    # Define your parameters here
    output_file = input.string(
        default="output.csv",
        label="Output File",
        tooltip="Name of the output file"
    )

    threshold = input.float(
        default=1.0,
        label="Threshold",
        min=0.0,
        max=100.0,
        tooltip="Threshold value for processing"
    )

    def run(self, df):
        """
        Main entry point for the script

        Args:
            df: pandas DataFrame with OHLCV data (if available)

        Returns:
            Any value or None
        """
        # Your script logic here
        print(f"Running {self.__class__.__name__}")
        print(f"Output file: {self.output_file}")
        print(f"Threshold: {self.threshold}")

        # Example: Process data
        if df is not None:
            print(f"DataFrame shape: {df.shape}")
            # Do something with df...

        return None
