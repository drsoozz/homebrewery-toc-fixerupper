"""
table_of_contents_transformer.py

This module provides a class for transforming Markdown-style table of contents files.
It can shift numbers inside the second pair of curly braces and merge chapter-subsection
lines into a single line. Intended for use with files in the 'files/' directory.

Usage:
    Run this script directly to apply all transformations to 'input.txt' and save
    the results to 'outputs.txt'.
"""

import os
import re
from typing import Callable, Optional

from dotenv import load_dotenv

load_dotenv()

PAGE_OFFSET = int(os.getenv("PAGE_OFFSET", "0"))

IO_FILEPATH = "files"


class TableOfContentsTransformer:
    """
    A class to transform a table of contents file by applying multiple line-based transformations.

    Attributes:
        filepath (str): Path to the input file.
        lines (list[str]): Lines of the file loaded into memory.

    Methods:
        load(): Load the file lines into memory.
        save(output_filename): Save the current lines to a file.
        apply(func): Apply a line-based transformation function to all lines.
        run_all(output_file): Run all transformations and save the results.
        shift_second_brace_numbers(x): Shift numbers inside the second pair of {{ }} by x.
        merge_chapter_lines(): Merge chapter title + subsection into one line, deleting the second line.
    """

    def __init__(self, filename: str = "input.txt"):
        """
        Initialize the transformer with a file.

        Args:
            filename (str): The name of the input file located in IO_FILEPATH. Defaults to 'input.txt'.
        """
        self.filepath = os.path.join(IO_FILEPATH, filename)
        self.lines: list[str] = []

        # Ensure the folder exists
        if not os.path.isdir(IO_FILEPATH):
            os.makedirs(IO_FILEPATH)

        self.load()

    def load(self) -> None:
        """Load the file contents into self.lines."""
        if not os.path.exists(self.filepath):
            raise FileNotFoundError(f"{self.filepath} does not exist.")
        with open(self.filepath, "r", encoding="utf-8") as f:
            self.lines = f.readlines()

    def save(self, output_filename: Optional[str] = None) -> None:
        """
        Save self.lines to a file.

        Args:
            output_filename: Name of the output file. Defaults to 'output.txt'.
        """
        output_name = output_filename or "output.txt"
        output_filepath = os.path.join(IO_FILEPATH, output_name)
        with open(output_filepath, "w", encoding="utf-8") as f:
            f.writelines(self.lines)

    def apply(self, func: Callable[[str], str]) -> None:
        """
        Apply a line-based transformation function to all lines.

        Args:
            func (Callable[[str], str]): A function that takes a line and returns a transformed line.
        """
        self.lines = [func(line) for line in self.lines]

    def run_all(self, output_file: str = "outputs.txt") -> None:
        """
        Run all defined transformations in sequence and save the results.

        Args:
            output_file (str): The name of the output file to save. Defaults to 'outputs.txt'.
        """
        self.load()
        self.shift_second_brace_numbers(x=PAGE_OFFSET)
        self.merge_chapter_lines()
        self.reindent_lines()
        self.save(output_file)

    # -------------------
    # Transformation methods
    # -------------------

    def shift_second_brace_numbers(self, x: int):
        """
        Shift numbers inside the second pair of {{ }} by x, preserving spaces.

        Example:
            Line: "- #### [{{ Feats}}{{ 97}}](#p97)"
            With x=6 -> "- #### [{{ Feats}}{{ 91}}](#p97)"
        """

        def shift(line: str) -> str:
            return re.sub(
                r"(\{\{\s*[^}]*\}\}\{\{)(\s*)(\d+)(\s*)(\}\})",
                lambda m: f"{m.group(1)}{m.group(2)}{int(m.group(3)) - x}{m.group(4)}{m.group(5)}",
                line,
            )

        self.lines = [shift(line) for line in self.lines]

    def merge_chapter_lines(self):
        """
        Merge chapter title + subsection into one line, preserving the number in the second
        pair of curly braces, and delete the second line.

        Example:
            Input:
                - ### [{{ Chapter 7}}{{109}}](#p115)
                - #### [{{ Items}}{{109}}](#p115)
            Output:
                - ### [{{ Chapter 7 - Items}}{{109}}](#p115)
        """
        new_lines = []
        skip_next = False

        for i in range(len(self.lines)):
            if skip_next:
                skip_next = False
                continue

            line = self.lines[i].rstrip()
            if i + 1 < len(self.lines):
                next_line = self.lines[i + 1].rstrip()

                line = self.lines[i].strip()
                next_line = self.lines[i + 1].strip()

                # Chapter line
                m1 = re.match(
                    r"\s*-\s+### \[\{\{ Chapter (\d+)\}\}\{\{\s*(\d+)\s*\}\}\]\(#p(\d+)\)",
                    line,
                )

                # Subsection line
                m2 = re.match(
                    r"\s*-\s+####\s*\[\{\{\s*(.+?)\s*\}\}\{\{\s*(\d+)\s*\}\}\]",
                    next_line,
                )

                if m1 and m2:
                    # Merge subsection text into chapter line, preserve number
                    merged_line = f"- ### [{{{{ Chapter {m1.group(1)} - {m2.group(1)} }}}}{{{{ {m1.group(2)}}}}}](#p{m1.group(3)})\n"
                    new_lines.append(merged_line)
                    skip_next = True
                    continue

            new_lines.append(line + "\n")

        self.lines = new_lines

    def reindent_lines(self):
        """
        Re-add leading whitespace to lines based on the number of hashtags (#) at the start.

        Rules:
            - 3 hashtags (###): 0 leading spaces
            - 4 hashtags (####): 2 leading spaces
            - 0 hashtags: 4 leading spaces
            - Anything else: keep as is
        """
        new_lines = []
        for line in self.lines:
            stripped = line.lstrip()
            if stripped.startswith("- #### "):  # check 4 hashtags first!
                new_lines.append("  " + stripped)
            elif stripped.startswith("- ### "):
                new_lines.append(stripped)
            elif stripped.startswith("- [{{"):  # list items with 0 hashtags
                new_lines.append("    " + stripped)
            else:
                new_lines.append(line)
        self.lines = new_lines


def main():
    """
    Main entry point.

    Instantiates the TableOfContentsTransformer, runs all transformations,
    and saves the output to 'outputs.txt'.
    """
    transformer = TableOfContentsTransformer(filename="input.txt")
    transformer.run_all()


if __name__ == "__main__":
    main()
