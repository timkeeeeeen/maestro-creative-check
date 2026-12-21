# Maestro Creative Check

Check a folder of single-image ads before you hand it to a media buyer. Get one row per export and placement, with the decoded dimensions, file size, any failed checks and the recommended canvas. The images stay on your computer.

For one file, use [Maestro’s browser checker](https://maestrogtm.com/facebook-ad-sizes/#file-checker). For a campaign folder, run the batch tool.

## Run it

Install [uv](https://docs.astral.sh/uv/) and put the exported JPG and PNG files in one folder. From this repository, run the following command.

```sh
uv run check.py ./exports -p instagram-feed -p facebook-stories > review.csv
```

You can also install Pillow 12.2 or later in a Python 3.10+ environment and use `python check.py`. The first uv run may download Python and Pillow. No API key or account is required. The checker makes no network requests.

Leave out `-p` to check all six placements. The choices are `facebook-feed`, `facebook-stories`, `facebook-reels`, `instagram-feed`, `instagram-stories` and `instagram-reels`. Use `--json` for automation. The tool writes its summary to standard error.

## Read the report

A designer exports a 1440 × 2560 image for Stories. A colleague also wants it in Instagram Feed. Here is what the two rows tell you.

| Placement | Result | Reason | Recommended export |
| --- | --- | --- | --- |
| Facebook Stories | PASS | The image clears the width and file size checks if it is 30 MB or smaller. | 1440 × 2560 |
| Instagram Feed | FAIL | Its 9:16 ratio is narrower than the 4:5 minimum. | 1440 × 1800 |

A 1080 × 1350 feed export can pass while `matches_canvas` is false. Decide whether to request a higher resolution separately. A repeated SHA-256 value means two files have identical bytes. The `same_bytes_as` column points to the first copy.

- **PASS** means the measured file passed the listed technical checks.
- **FAIL** identifies a size, dimension or ratio issue. Files over 30,000,000 bytes fail before decoding.
- **REVIEW** flags an unreadable file, mismatched extension, animation, symlink or local decoding limit. The 40-megapixel limit protects local memory.

Exit codes are 0 for all passes, 1 for any failed check or review and 2 for invalid input. Only top-level .jpg, .jpeg and .png names are checked. The tool applies EXIF orientation and leaves files unchanged. CSV output prefixes potentially active spreadsheet formulas in filenames with an apostrophe. JSON retains the original names. Reports include filenames and content hashes, so review them before sharing.

## Review a batch with your designer

Run `uv run check.py ./exports --json > review.json`, then open the file in the [report viewer](https://timkeeeeeen.github.io/maestro-creative-check/). Filter by placement and print the checks you want to share. The viewer processes the report in your browser. It shows filenames, so check the printed view before sending it to anyone.

Use [Discussions](https://github.com/timkeeeeeen/maestro-creative-check/discussions) for questions about your results. Start with [why a passing image can still need a crop check](https://github.com/timkeeeeeen/maestro-creative-check/discussions/1). Use made-up filenames and leave client files out of public threads.

## Scope and verification

The [image rules and source links](https://maestrogtm.com/facebook-ad-sizes/#current-facebook-and-instagram-image-ad-sizes) reflect the Awareness objective checked September 30, 2026. This version uses that snapshot. It does not check video, carousel layouts, safe zones, policy, final crops or platform acceptance. Confirm the live placement preview before publishing.

Run the tests with `uv run --with "Pillow>=12.2,<14" python -m unittest -v`. Tests create temporary local fixtures, including a rotated JPEG, a damaged PNG and a duplicate pair.
