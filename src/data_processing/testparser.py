from src.data_processing.parser import OpenITIParser

parser = OpenITIParser(
    raw_data_dir="data/raw/PER0675AH/data",
    output_dir="data/processed"
)

records = parser.run()
print(len(records))
