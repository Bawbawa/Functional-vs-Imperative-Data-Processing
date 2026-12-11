"""Launch the imperative pipeline (interactive or command-line)."""

from bootstrap import create_runtime
from presentation.app import main as run_app


def main():
    run_app(create_runtime("imperative"))


if __name__ == "__main__":
    main()
