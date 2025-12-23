package rans;

import java.util.Arrays;

/**
 * SymbolStats 负责统计符号频率并将其归一化到指定的精度。
 * 支持多个字符串共享同一个频率表。
 */
public class SymbolStats {
    private final int[] frequencies;
    private final int[] cumFreqs;
    private int totalFreq;
    private final int precision; // 频率精度，即 M = 2^precision
    private final int scale;     // 总频率 M
    private final int alphabetSize;

    public SymbolStats(int precision) {
        this(precision, 256);
    }

    public SymbolStats(int precision, int alphabetSize) {
        if (precision < 1 || precision > 16) {
            throw new IllegalArgumentException("Precision must be between 1 and 16");
        }
        this.precision = precision;
        this.scale = 1 << precision;
        this.alphabetSize = alphabetSize;
        this.frequencies = new int[alphabetSize];
        this.cumFreqs = new int[alphabetSize + 1];
    }

    /**
     * 统计字节数组中的符号频率。
     */
    public void update(byte[] data) {
        for (byte b : data) {
            frequencies[b & 0xFF]++;
        }
    }

    /**
     * 更新特定符号的频率。
     */
    public void updateSymbol(int symbol, int count) {
        if (symbol < 0 || symbol >= alphabetSize) {
            throw new IllegalArgumentException("Symbol out of range: " + symbol);
        }
        frequencies[symbol] += count;
    }

    /**
     * 将统计到的频率归一化到 2^precision。
     */
    public void normalize() {
        long sum = 0;
        int count = 0;
        for (int f : frequencies) {
            sum += f;
            if (f > 0) count++;
        }

        if (sum == 0) {
            return;
        }

        if (count > scale) {
            throw new IllegalStateException("Too many unique symbols for the given precision");
        }

        // 使用拉普拉斯平滑：给所有字符分配至少 1 的基础频率
        int normalizedSum = 0;
        for (int i = 0; i < alphabetSize; i++) {
            int n = 1;
            if (sum > 0 && frequencies[i] > 0) {
                // 预留 alphabetSize 的空间给所有字符，剩下的按比例分配
                n += (int) Math.round((double) frequencies[i] * (scale - alphabetSize) / sum);
            }
            frequencies[i] = n;
            normalizedSum += n;
        }

        // 处理舍入误差
        int i = 0;
        while (normalizedSum > scale) {
            if (frequencies[i] > 1) {
                frequencies[i]--;
                normalizedSum--;
            }
            i = (i + 1) % alphabetSize;
        }
        while (normalizedSum < scale) {
            frequencies[i]++;
            normalizedSum++;
            i = (i + 1) % alphabetSize;
        }

        // 计算累积频率
        cumFreqs[0] = 0;
        for (int j = 0; j < alphabetSize; j++) {
            cumFreqs[j + 1] = cumFreqs[j] + frequencies[j];
        }
        this.totalFreq = scale;
    }

    public int getFreq(int symbol) {
        return frequencies[symbol];
    }

    public int getCumFreq(int symbol) {
        return cumFreqs[symbol];
    }

    public int getTotalFreq() {
        return totalFreq;
    }

    public int getPrecision() {
        return precision;
    }

    /**
     * 根据累积频率值查找对应的符号。
     */
    public int findSymbol(int count) {
        int low = 0;
        int high = alphabetSize - 1;
        while (low <= high) {
            int mid = (low + high) >>> 1;
            if (cumFreqs[mid] <= count) {
                if (cumFreqs[mid + 1] > count) {
                    return mid;
                }
                low = mid + 1;
            } else {
                high = mid - 1;
            }
        }
        return -1;
    }

    public int[] getFrequencies() {
        return frequencies;
    }

    public int getAlphabetSize() {
        return alphabetSize;
    }
}
