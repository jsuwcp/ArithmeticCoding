
from .frequency_table import SimpleFrequencyTable, FlatFrequencyTable

class PpmModel:
    def __init__(self, order, symbol_limit, escape_symbol):
        if order < -1:
            raise ValueError("Order must be non-negative")
        self.order = order
        self.symbol_limit = symbol_limit
        self.escape_symbol = escape_symbol
        
        if order >= 0:
            self.root_context = PpmContext(symbol_limit, order >= 1)
            self.root_context.frequencies.increment(escape_symbol)
        else:
            self.root_context = None
            
        self.order_minus1_freqs = FlatFrequencyTable(symbol_limit)

    def increment_contexts(self, history, symbol):
        if self.order == -1:
            return
        
        ctx = self.root_context
        ctx.frequencies.increment(symbol)
        
        for i, sym in enumerate(history):
            sub_ctxs = ctx.sub_contexts
            if sub_ctxs is None:
                break
            
            sub_ctx = sub_ctxs.get(sym)
            if sub_ctx is None:
                sub_ctx = PpmContext(self.symbol_limit, i + 1 < self.order)
                sub_ctx.frequencies.increment(self.escape_symbol)
                sub_ctxs[sym] = sub_ctx
            
            ctx = sub_ctx
            ctx.frequencies.increment(symbol)


class PpmContext:
    def __init__(self, symbol_limit, has_sub_contexts):
        self.frequencies = SimpleFrequencyTable([0] * symbol_limit)
        self.sub_contexts = {} if has_sub_contexts else None
