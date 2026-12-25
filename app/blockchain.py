
import hashlib
import json
from time import time

from app.database import insert_ledger_block, fetch_ledger_blocks


class Blockchain:

    def __init__(self):
        self.chain = []

        # Restore previously saved blocks from SQLite.
        saved_blocks = fetch_ledger_blocks()

        for row in saved_blocks:
            block = {
                "index": row[0],
                "timestamp": row[1],
                "data": json.loads(row[2]),
                "previous_hash": row[3],
                "hash": row[4]
            }

            self.chain.append(block)

        # Create a genesis block only if the ledger is empty.
        if not self.chain:
            self.create_block(
                previous_hash="0",
                data="Genesis Block"
            )

    def hash(self, block):
        block_copy = {
            key: value
            for key, value in block.items()
            if key != "hash"
        }

        encoded_block = json.dumps(
            block_copy,
            sort_keys=True
        ).encode()

        return hashlib.sha256(encoded_block).hexdigest()

    def create_block(self, previous_hash, data):
        block = {
            "index": len(self.chain) + 1,
            "timestamp": str(time()),
            "data": data,
            "previous_hash": previous_hash
        }

        block["hash"] = self.hash(block)

        # Save permanently before adding to the in-memory chain.
        insert_ledger_block(block)

        self.chain.append(block)

        return block

    def get_previous_block(self):
        return self.chain[-1]

    def get_chain(self):
        return self.chain

    def is_chain_valid(self):
        if not self.chain:
            return False

        genesis = self.chain[0]

        if genesis["index"] != 1:
            return False

        if genesis["previous_hash"] != "0":
            return False

        if self.hash(genesis) != genesis["hash"]:
            return False

        for i in range(1, len(self.chain)):
            current_block = self.chain[i]
            previous_block = self.chain[i - 1]

            if current_block["index"] != i + 1:
                return False

            if current_block["previous_hash"] != previous_block["hash"]:
                return False

            if self.hash(current_block) != current_block["hash"]:
                return False

        return True
