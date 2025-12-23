package rans;

import java.io.ByteArrayOutputStream;
import java.util.ArrayList;
import java.util.List;

/**
 * RansEncoder 实现 rANS 编码逻辑。
 * 使用 64 位状态以支持高精度。
 */
public class RansEncoder {
    private final int stateBits;
    private final long lowerBound;
    private final int stateBytes;

    /**
     * 构造一个 rANS 编码器。
     * @param stateBits 状态位宽。
     *                  - 24位: 底噪 4 字节，适合短数据。
     *                  - 31位: 底噪 5 字节，适合大数据。
     */
    public RansEncoder(int stateBits) {
        if (stateBits < 8 || stateBits > 56) {
            throw new IllegalArgumentException("stateBits must be between 8 and 56");
        }
        this.stateBits = stateBits;
        this.lowerBound = 1L << stateBits;
        // 状态 x 的范围在 [L, L*256 - 1] 之间，所需字节数为 (stateBits + 8 + 7) / 8
        this.stateBytes = (stateBits + 7) / 8 + 1;
    }

    /**
     * 编码给定的字节数组。
     */
    public byte[] encode(byte[] data, SymbolStats stats) {
        long state = lowerBound;
        ByteArrayOutputStream out = new ByteArrayOutputStream();
        
        int precision = stats.getPrecision();
        
        // 核心兼容性检查
        if (precision > stateBits) {
            throw new IllegalArgumentException(String.format(
                "频率精度 (%d) 超过了当前编码器的位宽限制 (%d)。",
                precision, stateBits));
        }
        
        int scale = 1 << precision;

        // rANS 编码是从后往前的
        for (int i = data.length - 1; i >= 0; i--) {
            int symbol = data[i] & 0xFF;
            int freq = stats.getFreq(symbol);
            int cumFreq = stats.getCumFreq(symbol);

            // 归一化状态，防止溢出
            long maxState = (lowerBound >> precision) * freq << 8;
            while (state >= maxState) {
                out.write((int) (state & 0xFF));
                state >>= 8;
            }

            // rANS 核心编码公式
            state = (state / freq) * scale + (state % freq) + cumFreq;
        }

        // 写入最终状态（根据位宽自动计算字节数）
        for (int i = stateBytes - 1; i >= 0; i--) {
            out.write((int) ((state >> (8 * i)) & 0xFF));
        }

        // 翻转输出
        byte[] encoded = out.toByteArray();
        reverse(encoded);
        return encoded;
    }

    /**
     * 使用统一变长符号模型进行编码。
     */
    public byte[] encodeUnified(List<Integer> tokens, SymbolStats stats) {
        long state = lowerBound;
        ByteArrayOutputStream out = new ByteArrayOutputStream();
        
        int precision = stats.getPrecision();
        int scale = 1 << precision;

        // rANS 编码是从后往前的
        for (int i = tokens.size() - 1; i >= 0; i--) {
            int symbol = tokens.get(i);
            int freq = stats.getFreq(symbol);
            int cumFreq = stats.getCumFreq(symbol);

            // 归一化状态
            long maxState = (lowerBound >> precision) * freq << 8;
            while (state >= maxState) {
                out.write((int) (state & 0xFF));
                state >>= 8;
            }

            // rANS 核心编码公式
            state = (state / freq) * scale + (state % freq) + cumFreq;
        }

        // 写入最终状态
        for (int i = stateBytes - 1; i >= 0; i--) {
            out.write((int) ((state >> (8 * i)) & 0xFF));
        }

        byte[] encoded = out.toByteArray();
        reverse(encoded);
        return encoded;
    }

    private void reverse(byte[] array) {
        int i = 0;
        int j = array.length - 1;
        while (i < j) {
            byte temp = array[i];
            array[i] = array[j];
            array[j] = temp;
            i++;
            j--;
        }
    }
}
