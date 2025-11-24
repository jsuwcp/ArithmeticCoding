
from .frequency_table import SimpleFrequencyTable

def get_frequency_table_from_file(filepath):
    freqs = [0] * 257  # 256 symbols + 1 EOF
    try:
        with open(filepath, 'rb') as f:
            while True:
                b = f.read(1)
                if len(b) == 0:
                    break
                freqs[b[0]] += 1
    except IOError:
        print(f"Could not read file: {filepath}")
        return None
    
    freqs[256] = 1  # EOF symbol
    return SimpleFrequencyTable(freqs)
