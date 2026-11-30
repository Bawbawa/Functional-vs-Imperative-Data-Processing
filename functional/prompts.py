def get_dataset_path():
    print("\nSupported formats: CSV, JSON, SQLite")
    return input("Enter the full path to your dataset: ").strip()


def confirm_format(file_format):
    print(f"\nDetected dataset format: {file_format.upper()}")

    while True:
        answer = input("Is this correct? (Y/N): ").strip().upper()

        if answer in ("Y", "N"):
            return answer == "Y"

        print("Invalid input. Please enter Y or N.")