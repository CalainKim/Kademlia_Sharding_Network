import hashlib
import random


def random_node_id(id_bits):
    return random.getrandbits(id_bits)


def xor_distance(left_id, right_id):
    return left_id ^ right_id


def hash_to_id(value, id_bits):
    digest = hashlib.sha1(str(value).encode("utf-8")).digest()
    return int.from_bytes(digest, "big") % (2**id_bits)


def bucket_index(owner_id, target_id, id_bits):
    distance = xor_distance(owner_id, target_id)
    if distance == 0:
        return None
    index = distance.bit_length() - 1
    return min(index, id_bits - 1)

