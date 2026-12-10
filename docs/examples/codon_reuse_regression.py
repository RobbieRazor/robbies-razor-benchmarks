"""Regression for the forward-label reuse example in Robbie George's CodeX.

Run from the repository root with Python 3:
    python3 docs/examples/codon_reuse_regression.py

Input: NCBI translation table 1, ordinary codon labels, one shared stop label.
Source: https://www.ncbi.nlm.nih.gov/Taxonomy/Utils/wprintgc.cgi#SG1
Worked example: https://www.robbiegeorgephotography.com/codex#codex-codon-torus

Question: given only a triplet's forward label, can the label of its reverse
complement be recovered exactly? A missing answer means defer to the triplet.
Each of the 64 triplets is tested once, independently of biological frequency.
"""

import unittest
from collections import defaultdict
from itertools import combinations, product


BASES = "TCAG"
AMINO_ACIDS = (
    "FFLLSSSSYY**CC*W"
    "LLLLPPPPHHQQRRRR"
    "IIIMTTTTNNKKSSRR"
    "VVVVAAAADDEEGGGG"
)
TRIPLETS = tuple("".join(letters) for letters in product(BASES, repeat=3))
STANDARD_CODE = dict(zip(TRIPLETS, AMINO_ACIDS))
COMPLEMENT = str.maketrans("ACGT", "TGCA")


def reverse_complement(triplet):
    return triplet.translate(COMPLEMENT)[::-1]


def reusable_answers(code):
    """Keep a forward label only when every triplet with that label agrees."""
    candidates = defaultdict(set)
    for triplet, forward in code.items():
        candidates[forward].add(code[reverse_complement(triplet)])
    return {
        forward: next(iter(outputs))
        for forward, outputs in candidates.items()
        if len(outputs) == 1
    }


class CodonReuseRegression(unittest.TestCase):
    def test_every_decision_and_returned_label(self):
        # Frozen independent expectations: Q -> L, M -> H and W -> P.
        # Every unlisted triplet must receive a deferral from this guard.
        approved = {"CAA": "L", "CAG": "L", "ATG": "H", "TGG": "P"}
        self.assertEqual(len(AMINO_ACIDS), 64)
        self.assertEqual(len(STANDARD_CODE), 64)
        self.assertEqual(len(set(STANDARD_CODE.values())), 21)
        guard = reusable_answers(STANDARD_CODE)
        for triplet in TRIPLETS:
            with self.subTest(triplet=triplet):
                self.assertEqual(guard.get(STANDARD_CODE[triplet]), approved.get(triplet))

    def test_glutamine_preserves_reverse_answer(self):
        self.assertEqual((STANDARD_CODE["CAA"], STANDARD_CODE["CAG"]), ("Q", "Q"))
        reverse = (reverse_complement("CAA"), reverse_complement("CAG"))
        self.assertEqual(reverse, ("TTG", "CTG"))
        self.assertEqual(tuple(STANDARD_CODE[t] for t in reverse), ("L", "L"))
        self.assertEqual(reusable_answers(STANDARD_CODE).get("Q"), "L")

    def test_glutamate_requires_original_triplet(self):
        self.assertEqual((STANDARD_CODE["GAA"], STANDARD_CODE["GAG"]), ("E", "E"))
        reverse = (reverse_complement("GAA"), reverse_complement("GAG"))
        self.assertEqual(reverse, ("TTC", "CTC"))
        self.assertEqual(tuple(STANDARD_CODE[t] for t in reverse), ("F", "L"))
        self.assertNotIn("E", reusable_answers(STANDARD_CODE))

    def test_pairwise_counts(self):
        # Pairwise agreement and whole-class reuse answer different questions.
        readings = {
            t: (forward, STANDARD_CODE[reverse_complement(t)])
            for t, forward in STANDARD_CODE.items()
        }
        self.assertEqual(len(set(readings.values())), 56)
        same_forward = same_both = 0
        for left, right in combinations(TRIPLETS, 2):
            same_forward += STANDARD_CODE[left] == STANDARD_CODE[right]
            same_both += readings[left] == readings[right]
        self.assertEqual((same_forward, same_both), (90, 8))


if __name__ == "__main__":
    unittest.main(verbosity=2)
