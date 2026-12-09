import hashlib
import json
from time import time

class Blockchain:
    def __init__(self):
        self.chain = []
        self.create_block(voter="0", candidate="Genesis", previous_hash="0")

    def create_block(self, voter, candidate, previous_hash):
        block = {
            'index': len(self.chain) + 1,
            'timestamp': time(),
            'voter': voter,
            'candidate': candidate,
            'previous_hash': previous_hash,
        }
        block['hash'] = self.hash(block)
        self.chain.append(block)
        return block

    def hash(self, block):
        # Exclude the 'hash' field itself so the value is stable
        # whether it's computed during creation or during validation.
        block_copy = {k: v for k, v in block.items() if k != 'hash'}
        encoded_block = json.dumps(block_copy, sort_keys=True).encode()
        return hashlib.sha256(encoded_block).hexdigest()

    def get_previous_block(self):
        return self.chain[-1]

    def is_chain_valid(self):
        for i in range(1, len(self.chain)):
            prev = self.chain[i-1]
            curr = self.chain[i]

            if curr['previous_hash'] != prev['hash']:
                return False

            if curr['hash'] != self.hash(curr):
                return False

        return True

    def get_last_block(self):
        return self.chain[-1]