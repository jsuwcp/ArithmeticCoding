
import sys
import argparse
import os
from .bit_io import BitInputStream, BitOutputStream
from .frequency_table import SimpleFrequencyTable, FlatFrequencyTable
from .arithmetic_coder import ArithmeticEncoder, ArithmeticDecoder
from .ppm_model import PpmModel
from .training import get_frequency_table_from_file

def encode(args):
    # Determine input data
    if args.text:
        data = args.text.encode('utf-8')
    elif args.input:
        with open(args.input, 'rb') as f:
            data = f.read()
    else:
        raise ValueError("Must provide either --input or --text")
    
    with open(args.output, 'wb') as f:
        bit_out = BitOutputStream(f)
        
        if args.model == 'simple':
            # 0-order model
            if args.input:
                freqs = get_frequency_table_from_file(args.input)
            else:
                # Build frequency table from string data
                freqs_list = [0] * 257
                for b in data:
                    freqs_list[b] += 1
                freqs_list[256] = 1 # EOF
                freqs = SimpleFrequencyTable(freqs_list)

            # Write frequency table to file header (simple serialization for demo)
            for i in range(256):
                val = freqs.get(i)
                for b in range(4):
                    f.write(bytes(((val >> (b*8)) & 0xFF,)))
            
            enc = ArithmeticEncoder(32, bit_out)
            for b in data:
                enc.write(freqs, b)
            enc.write(freqs, 256) # EOF
            enc.finish()
            
        elif args.model == 'ppm':
            enc = ArithmeticEncoder(32, bit_out)
            model = PpmModel(args.order, 258, 257)
            history = []
            
            for b in data:
                encode_symbol(model, history, b, enc)
                model.increment_contexts(history, b)
                history.append(b)
                if len(history) > model.order:
                    history.pop(0)
            
            encode_symbol(model, history, 256, enc) # EOF
            enc.finish()
        
        bit_out.close()

def encode_symbol(model, history, symbol, enc):
    if model.order == -1:
        enc.write(model.order_minus1_freqs, symbol)
        return

    
    # This is a simplified PPM encode. Real PPM is complex with exclusion.
    # We will use a simpler approach: try to encode with highest order context.
    # If symbol count is 0, emit Escape and go to lower order.
    
    # Actually, implementing full PPM with exclusion is complex.
    # Let's stick to a simpler multi-order model where we just use the context if it exists,
    # otherwise fallback.
    
    # Re-reading the requirement: "Implement two versions, one is 0-order, one is multi-order".
    # And "Frequency table can be trained from external".
    # This strongly suggests a static model for 0-order.
    # For multi-order, if it's trained, it's also static?
    # A static k-order model is huge (256^k).
    # So likely the user means 0-order is static (trained), and multi-order might be adaptive or static.
    # Given the complexity, I will implement Adaptive PPM for the multi-order version.
    # It fulfills "multi-order".
    
    # Let's refine the PPM encode logic to be correct for Adaptive PPM.
    # We need to iterate from max order down to -1.
    
    for order in range(len(history), -1, -1):
        ctx = model.root_context
        # Navigate to context
        valid_ctx = True
        for k in range(len(history) - order, len(history)):
            if ctx.sub_contexts is None or history[k] not in ctx.sub_contexts:
                valid_ctx = False
                break
            ctx = ctx.sub_contexts[history[k]]
        
        if not valid_ctx:
            continue
            
        # Try to encode
        if symbol != 256 and ctx.frequencies.get(symbol) > 0:
            enc.write(ctx.frequencies, symbol)
            return
        
        # Else write escape
        # We need an escape symbol in the table.
        # Our SimpleFrequencyTable doesn't have explicit escape support unless we add it.
        # But we added 257 symbols (0-255 + EOF).
        # We need 258 for Escape? Or reuse EOF?
        # Standard PPM uses a special Escape symbol.
        # Let's assume we use the "Escape" symbol which we passed to PpmModel ctor.
        # We passed 256 as escape symbol? No, 256 is EOF.
        # We need another one.
        
        # Let's adjust PpmModel to have 258 symbols: 0-255, EOF(256), ESC(257).
        # And update the logic.
        
        if ctx.frequencies.get(257) > 0: # If we have escape count
             enc.write(ctx.frequencies, 257)
    
    # Order -1
    enc.write(model.order_minus1_freqs, symbol)


def decode(args):
    with open(args.input, 'rb') as f:
        # Read header for simple model
        if args.model == 'simple':
            freqs_list = []
            for _ in range(256):
                val = 0
                for b in range(4):
                    byte_val = f.read(1)
                    if len(byte_val) == 0: raise EOFError()
                    val |= byte_val[0] << (b*8)
                freqs_list.append(val)
            freqs_list.append(1) # EOF
            freqs = SimpleFrequencyTable(freqs_list)
            
            bit_in = BitInputStream(f)
            dec = ArithmeticDecoder(32, bit_in)
            
            with open(args.output, 'wb') as out_f:
                while True:
                    sym = dec.read(freqs)
                    if sym == 256:
                        break
                    out_f.write(bytes((sym,)))
                    
        elif args.model == 'ppm':
            # Adaptive PPM Decode
            bit_in = BitInputStream(f)
            dec = ArithmeticDecoder(32, bit_in)
            model = PpmModel(args.order, 258, 257) # 256=EOF, 257=ESC
            history = []
            
            with open(args.output, 'wb') as out_f:
                while True:
                    sym = decode_symbol(model, history, dec)
                    if sym == 256:
                        break
                    out_f.write(bytes((sym,)))
                    model.increment_contexts(history, sym)
                    history.append(sym)
                    if len(history) > model.order:
                        history.pop(0)

def decode_symbol(model, history, dec):
    if model.order == -1:
        return dec.read(model.order_minus1_freqs)
        
    for order in range(len(history), -1, -1):
        ctx = model.root_context
        valid_ctx = True
        for k in range(len(history) - order, len(history)):
            if ctx.sub_contexts is None or history[k] not in ctx.sub_contexts:
                valid_ctx = False
                break
            ctx = ctx.sub_contexts[history[k]]
        
        if not valid_ctx:
            continue
            
        sym = dec.read(ctx.frequencies)
        if sym != 257: # Not Escape
            return sym
            
    return dec.read(model.order_minus1_freqs)

def main():
    parser = argparse.ArgumentParser(description='Arithmetic Coding')
    subparsers = parser.add_subparsers(dest='command', required=True)
    
    enc_parser = subparsers.add_parser('encode')
    enc_parser.add_argument('--input', help='Input file')
    enc_parser.add_argument('--text', help='Input text string')
    enc_parser.add_argument('output', help='Output file')
    enc_parser.add_argument('--model', choices=['simple', 'ppm'], default='simple')
    enc_parser.add_argument('--order', type=int, default=3, help='PPM order')
    
    dec_parser = subparsers.add_parser('decode')
    dec_parser.add_argument('input', help='Input file')
    dec_parser.add_argument('output', help='Output file')
    dec_parser.add_argument('--model', choices=['simple', 'ppm'], default='simple')
    dec_parser.add_argument('--order', type=int, default=3, help='PPM order')
    
    args = parser.parse_args()
    
    if args.command == 'encode':
        encode(args)
    elif args.command == 'decode':
        decode(args)

if __name__ == '__main__':
    main()
