from prompts import get_dataset_path, confirm_format
from schema import validate_path, detect_format


def main():

    while True:

        try:
            # Get dataset path
            path = get_dataset_path()

            # Validate path
            dataset_path = validate_path(path)

            # Detect format
            file_format = detect_format(dataset_path)

            # Confirm detected format
            if confirm_format(file_format):
                print("\nFormat confirmed successfully!")
                break

            print("\nPlease enter the dataset path again.")

        except (FileNotFoundError, ValueError) as error:
            print(f"\nERROR: {error}")
            print("Please try again.")


if __name__ == "__main__":
    main()