from src.utils import bucket_index, xor_distance


def test_xor_distance():
    assert xor_distance(0b101100, 0b101000) == 0b000100


def test_bucket_index():
    assert bucket_index(0b0000, 0b0001, 4) == 0
    assert bucket_index(0b0000, 0b1000, 4) == 3

