import abc

class FrequencyTable(abc.ABC):
    
    @abc.abstractmethod
    def get_symbol_limit(self):
        pass
    
    @abc.abstractmethod
    def get(self, symbol):
        pass
    
    @abc.abstractmethod
    def get_total(self):
        pass
    
    @abc.abstractmethod
    def get_low(self, symbol):
        pass
    
    @abc.abstractmethod
    def get_high(self, symbol):
        pass
    
    @abc.abstractmethod
    def increment(self, symbol):
        pass
    
    @abc.abstractmethod
    def get_total(self):
        pass


class SimpleFrequencyTable(FrequencyTable):
    
    def __init__(self, frequencies):
        self.frequencies = list(frequencies)  # Make a copy
        self.cumulative = None
        self.total = sum(self.frequencies)
        if len(self.frequencies) < 1:
            raise ValueError("At least 1 symbol needed")
        if any(x < 0 for x in self.frequencies):
            raise ValueError("Negative frequency")
        self._init_cumulative()

    def _init_cumulative(self):
        self.cumulative = [0] * (len(self.frequencies) + 1)
        sum_val = 0
        for i, freq in enumerate(self.frequencies):
            sum_val += freq
            self.cumulative[i + 1] = sum_val
        self.total = sum_val

    def get_symbol_limit(self):
        return len(self.frequencies)
    
    def get(self, symbol):
        self._check_symbol(symbol)
        return self.frequencies[symbol]
    
    def get_total(self):
        return self.total
    
    def get_low(self, symbol):
        self._check_symbol(symbol)
        return self.cumulative[symbol]
    
    def get_high(self, symbol):
        self._check_symbol(symbol)
        return self.cumulative[symbol + 1]
    
    def increment(self, symbol):
        self._check_symbol(symbol)
        self.frequencies[symbol] += 1
        self.total += 1
        # Rebuild cumulative - optimization possible but keeping it simple for now
        self._init_cumulative()

    def _check_symbol(self, symbol):
        if not (0 <= symbol < len(self.frequencies)):
            raise ValueError("Symbol out of range")
    
    def __str__(self):
        return str(self.frequencies)


class FlatFrequencyTable(SimpleFrequencyTable):
    def __init__(self, num_symbols):
        super().__init__([1] * num_symbols)
