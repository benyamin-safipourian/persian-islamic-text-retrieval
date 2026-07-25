from src.data_processing.parser import OpenITIParser

parser = OpenITIParser(
    raw_data_dir="data/raw/PER0675AH/data",
    output_dir="data/processed"
)

files = parser.discover_text_files()
records = parser.build_records(files[0])

print("num records:", len(records))
print(records[0])
