
import sys

class ArithmeticCoderBase:
    def __init__(self, num_bits):
        if num_bits < 1:
            raise ValueError("State size out of range")
        self.num_bits = num_bits
        self.full_range = 1 << self.num_bits
        self.half_range = self.full_range >> 1
        self.quarter_range = self.half_range >> 1
        self.minimum_range = self.quarter_range + 2
        self.maximum_total = self.minimum_range
        self.state_mask = self.full_range - 1
        self.low = 0
        self.high = self.state_mask

    def update(self, freqs, symbol):
        low = self.low
        high = self.high
        range_val = high - low + 1
        
        total = freqs.get_total()
        sym_low = freqs.get_low(symbol)
        sym_high = freqs.get_high(symbol)
        
        if sym_low == sym_high:
            raise ValueError("Symbol has zero frequency")
        if total > self.maximum_total:
            raise ValueError("Cannot encode with max total")

        new_low = low + sym_low * range_val // total
        new_high = low + sym_high * range_val // total - 1
        self.low = new_low
        self.high = new_high
        
        while ((self.low ^ self.high) & self.half_range) == 0:
            self.shift()
            self.low = ((self.low << 1) & self.state_mask)
            self.high = ((self.high << 1) & self.state_mask) | 1
        
        while (self.low & ~self.high & self.quarter_range) != 0:
            self.underflow()
            self.low = (self.low << 1) ^ self.half_range
            self.high = ((self.high ^ self.half_range) << 1) | self.half_range | 1

    def shift(self):
        pass

    def underflow(self):
        pass


class ArithmeticEncoder(ArithmeticCoderBase):
    def __init__(self, num_bits, bit_out):
        super().__init__(num_bits)
        self.output = bit_out
        self.num_underflow = 0
    
    def write(self, freqs, symbol):
        self.update(freqs, symbol)

    def shift(self):
        bit = self.low >> (self.num_bits - 1)
        self.output.write(bit)
        for _ in range(self.num_underflow):
            self.output.write(bit ^ 1)
        self.num_underflow = 0

    def underflow(self):
        self.num_underflow += 1

    def finish(self):
        self.output.write(1)
        # Flush underflow bits
        # We chose '1' (upper half), so underflow bits (middle) resolve to '0'
        for _ in range(self.num_underflow):
            self.output.write(0)


class ArithmeticDecoder(ArithmeticCoderBase):
    def __init__(self, num_bits, bit_in):
        super().__init__(num_bits)
        self.input = bit_in
        self.code = 0
        for _ in range(self.num_bits):
            self.code = (self.code << 1) | self.read_code_bit()
    
    def read(self, freqs):
        total = freqs.get_total()
        if total > self.maximum_total:
            raise ValueError("Cannot decode with max total")
        
        range_val = self.high - self.low + 1
        offset = self.code - self.low
        value = ((offset + 1) * total - 1) // range_val
        
        start = 0
        end = freqs.get_symbol_limit()
        while end - start > 1:
            mid = (start + end) // 2
            if freqs.get_low(mid) > value:
                end = mid
            else:
                start = mid
        
        symbol = start
        self.update(freqs, symbol)
        return symbol

    def shift(self):
        self.code = ((self.code << 1) & self.state_mask) | self.read_code_bit()

    def underflow(self):
        self.code = (self.code & self.half_range) | ((self.code << 1) & (self.state_mask >> 1)) | self.read_code_bit()

    def read_code_bit(self):
        temp = self.input.read()
        if temp == -1:
            return 0
        return temp
