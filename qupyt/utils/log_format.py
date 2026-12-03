"""Log formatter that pads a line and puts a value at its right end."""

import logging

LINE_WIDTH = 100
FILL_CHARACTER = "."
# Fill characters used when the line is already longer than LINE_WIDTH.
MINIMUM_FILL = 2


class PaddedFormatter(logging.Formatter):
    """Pad the line with dots and append the ``right`` value from ``extra``.

    Usage: ``logger.info("Opening SRS", extra={"right": "done"})``.
    Without ``right`` the line is not padded. For a multi-line message only
    the last line is padded. A traceback is appended after the padded line.
    """

    def formatMessage(self, record: logging.LogRecord) -> str:
        """Format the record and pad its last line up to the ``right`` value.

        Args:
            record: Log record; ``record.right`` is set by ``extra={"right": ...}``.

        Returns:
            The formatted line, padded and ending with the ``right`` value.
        """
        line = super().formatMessage(record)
        right = getattr(record, "right", None)
        if right is None:
            return line
        earlier_lines, newline, last_line = line.rpartition("\n")
        right_text = f" {right}"
        fill_length = max(
            LINE_WIDTH - len(last_line) - len(" ") - len(right_text), MINIMUM_FILL
        )
        padded_line = f"{last_line} {FILL_CHARACTER * fill_length}{right_text}"
        return f"{earlier_lines}{newline}{padded_line}"


if __name__ == "__main__":
    handler = logging.StreamHandler()
    handler.setFormatter(
        PaddedFormatter(
            "%(levelname)-8s %(asctime)s %(name)s: %(message)s",
            datefmt="%Y/%m/%d %I:%M:%S %p",
        )
    )
    logging.basicConfig(handlers=[handler], level=logging.DEBUG)
    logger = logging.getLogger("qupyt.hardware.visa_handler")

    logger.info("Opening SRS", extra={"right": "done"})
    logger.info("Set frequency channel 1 to", extra={"right": 2.87e9})
    logger.info("A message that is too long for the line width", extra={"right": "done"})
    logger.warning("No extra: not padded")
    logger.info("first line\nsecond line", extra={"right": "done"})
    try:
        1 / 0
    except ZeroDivisionError:
        logger.exception("Division failed", extra={"right": "failed"})
