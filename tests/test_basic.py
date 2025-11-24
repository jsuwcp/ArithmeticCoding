
import unittest
import io
import os
import sys

# Add project root to sys.path to allow running this script directly
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from arithmetic_coding.bit_io import BitOutputStream, BitInputStream
from arithmetic_coding.frequency_table import SimpleFrequencyTable
from arithmetic_coding.arithmetic_coder import ArithmeticEncoder, ArithmeticDecoder

class TestBitIO(unittest.TestCase):
    def test_bit_io(self):
        buf = io.BytesIO()
        out = BitOutputStream(buf)
        out.write(0)
        out.write(1)
        out.write(0)
        out.write(1)
        out.write(1)
        out.write(0)
        out.write(0)
        out.write(1) # 01011001 = 0x59
        out.close()
        
        buf.seek(0)
        inp = BitInputStream(buf)
        self.assertEqual(inp.read(), 0)
        self.assertEqual(inp.read(), 1)
        self.assertEqual(inp.read(), 0)
        self.assertEqual(inp.read(), 1)
        self.assertEqual(inp.read(), 1)
        self.assertEqual(inp.read(), 0)
        self.assertEqual(inp.read(), 0)
        self.assertEqual(inp.read(), 1)
        self.assertEqual(inp.read(), -1)

class TestArithmeticCoding(unittest.TestCase):
    def test_round_trip(self):
        # 0-order test
        freqs = SimpleFrequencyTable([1, 1, 1, 1]) # 4 symbols
        buf = io.BytesIO()
        out = BitOutputStream(buf)
        enc = ArithmeticEncoder(32, out)
        
        data = [0, 1, 2, 3, 0, 1, 2, 3]
        for sym in data:
            enc.write(freqs, sym)
        enc.finish()
        out.close()
        
        buf.seek(0)
        inp = BitInputStream(buf)
        dec = ArithmeticDecoder(32, inp)
        
        decoded = []
        for _ in range(len(data)):
            decoded.append(dec.read(freqs))
            
        self.assertEqual(data, decoded)

if __name__ == '__main__':
    unittest.main()
