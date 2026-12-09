"""Log Accuracy Lab: a deterministic, offline log2 accuracy and speed bench.

The package measures three independent log2 implementations against a
high-precision ``decimal.Decimal`` reference.  It intentionally avoids
``math.log2`` for reference values so that the platform libm is never treated
as ground truth.
"""

__version__ = "1.0.0"

__all__ = ["__version__"]
