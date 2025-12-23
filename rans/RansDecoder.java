package rans;

import java.nio.ByteBuffer;
import java.util.ArrayList;
import java.util.List;

/**
 * RansDecoder 实现 rANS 解码逻辑。
 */
public class RansDecoder {
    private final int stateBits;
    private final long lowerBound;
    private final int stateBytes;

    public RansDecoder(int stateBits) {
        this.stateBits = stateBits;
        this.lowerBound = 1L << stateBits;
        this.stateBytes = (stateBits + 7) / 8 + 1;
    }

    public byte[] decode(byte[] encodedData, int originalLength, SymbolStats stats) {
        if (originalLength == 0) return new byte[0];

        int precision = stats.getPrecision();
        int mask = (1 << precision) - 1;

        // 读取初始状态（根据位宽自动计算字节数）
        if (encodedData.length < stateBytes) {
            throw new IllegalArgumentException("Encoded data too short");
        }
        long state = 0;
        for (int i = 0; i < stateBytes; i++) {
            state |= ((long) (encodedData[i] & 0xFF)) << (8 * i);
        }

        int offset = stateBytes;
        byte[] decoded = new byte[originalLength];

        for (int i = 0; i < originalLength; i++) {
            // 获取当前符号在累积频率表中的位置
            int slot = (int) (state & mask);
            int symbol = stats.findSymbol(slot);
            decoded[i] = (byte) symbol;

            int freq = stats.getFreq(symbol);
            int cumFreq = stats.getCumFreq(symbol);

            // rANS 核心解码公式
            state = freq * (state >> precision) + (slot - cumFreq);

            // 状态归一化
            while (state < lowerBound && offset < encodedData.length) {
                state = (state << 8) | (encodedData[offset] & 0xFF);
                offset++;
            }
        }

        return decoded;
    }

    /**
     * 使用统一变长符号模型进行解码。
     */
    public List<Integer> decodeUnified(byte[] encodedData, int tokenCount, SymbolStats stats) {
        if (tokenCount == 0) return new ArrayList<>();

        int precision = stats.getPrecision();
        int mask = (1 << precision) - 1;

        if (encodedData.length < stateBytes) {
            throw new IllegalArgumentException("Encoded data too short");
        }
        long state = 0;
        for (int i = 0; i < stateBytes; i++) {
            state |= ((long) (encodedData[i] & 0xFF)) << (8 * i);
        }

        int offset = stateBytes;
        List<Integer> tokens = new ArrayList<>(tokenCount);

        for (int i = 0; i < tokenCount; i++) {
            int slot = (int) (state & mask);
            int symbol = stats.findSymbol(slot);
            tokens.add(symbol);

            int freq = stats.getFreq(symbol);
            int cumFreq = stats.getCumFreq(symbol);

            // rANS 核心解码公式
            state = freq * (state >> precision) + (slot - cumFreq);

            // 状态归一化
            while (state < lowerBound && offset < encodedData.length) {
                state = (state << 8) | (encodedData[offset] & 0xFF);
                offset++;
            }
        }

        return tokens;
    }
}
