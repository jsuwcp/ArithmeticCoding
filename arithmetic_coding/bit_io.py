
class BitOutputStream:
    def __init__(self, out, close_file=False):
        self.out = out
        self.current_byte = 0
        self.num_bits_filled = 0
        self.close_file = close_file

    def write(self, b):
        if b not in (0, 1):
            raise ValueError("Argument must be 0 or 1")
        self.current_byte = (self.current_byte << 1) | b
        self.num_bits_filled += 1
        if self.num_bits_filled == 8:
            self.out.write(bytes((self.current_byte,)))
            self.current_byte = 0
            self.num_bits_filled = 0

    def close(self):
        while self.num_bits_filled != 0:
            self.write(0)
        if self.close_file:
            self.out.close()


class BitInputStream:
    def __init__(self, inp, close_file=False):
        self.inp = inp
        self.current_byte = 0
        self.num_bits_remaining = 0
        self.close_file = close_file

    def read(self):
        if self.current_byte == -1:
            return -1
        if self.num_bits_remaining == 0:
            b = self.inp.read(1)
            if len(b) == 0:
                self.current_byte = -1
                return -1
            self.current_byte = b[0]
            self.num_bits_remaining = 8
        
        self.num_bits_remaining -= 1
        return (self.current_byte >> self.num_bits_remaining) & 1

    def read_no_eof(self):
        result = self.read()
        if result == -1:
            raise EOFError()
        return result

    def close(self):
        if self.close_file:
            self.inp.close()
            self.current_byte = -1
            self.num_bits_remaining = 0
