package rans;

import java.util.Arrays;
import java.util.List;

public class RansTest {
    private static final int TEST_STATE_BITS = 24; // 建议使用 24 或 31 以获得更好的稳定性

    public static void main(String[] args) {
        // 检查兼容性
        System.out.println("Config: StateBits=" + TEST_STATE_BITS);
        
//        testSingleString();
//        testSharedStats();
//        testDifferentPrecision();
        
//        runBenchmarks("Uniform Distribution", RansTest::generateUniformData);
//        runBenchmarks("Skewed Distribution (a:50%, b:30%)", RansTest::generateSkewedData);
//        runBenchmarks("Patterned Data (Repetitive)", RansTest::generatePatternData);
        
        runSharedTableBenchmark();
        runUnifiedBenchmark();
//        runUnifiedBenchmark();
        
        System.out.println("\nAll tests finished!");
    }

    private static void runUnifiedBenchmark() {
        System.out.println("\n--- Unified VLM Benchmark (Variable Length Symbols) ---");
        System.out.println("Data: Mixed patterns and text-like repetitions");
        
        int precision = 12;
        int maxSymbolLen = 4;
        int maxAlphabetSize = 1024;
        int iterations = 50;
        int[] lengths = {10, 20, 50, 100, 500, 2000, 5000};

        for (int len : lengths) {
            long totalActualBytes = 0;
            long totalUnifiedBytes = 0;

            for (int i = 0; i < iterations; i++) {
                // 生成更复杂的数据：混合了长重复和随机字节
                byte[] data = new byte[len];
                for (int j = 0; j < len; ) {
                    double r = Math.random();
                    if (r < 0.4 && j + 10 < len) {
                        // 重复的长子串
                        byte[] pattern = "PATTERN123".getBytes();
                        System.arraycopy(pattern, 0, data, j, pattern.length);
                        j += pattern.length;
                    } else {
                        data[j++] = (byte)(Math.random() * 256);
                    }
                }

                // 0-Order Stats
                SymbolStats stats0 = new SymbolStats(precision, 256);
                stats0.update(data);
                stats0.normalize();

                // Unified VLM Stats
                UnifiedSymbolTable vlmTable = new UnifiedSymbolTable(precision, maxSymbolLen);
                vlmTable.buildFromData(data, maxAlphabetSize);
                List<Integer> tokens = vlmTable.tokenize(data);
                SymbolStats statsVlm = vlmTable.getStats(tokens);

                RansEncoder encoder = new RansEncoder(TEST_STATE_BITS);
                
                // 0-Order rANS
                byte[] encoded0 = encoder.encode(data, stats0);
                totalActualBytes += encoded0.length;
                
                // Unified VLM rANS
                byte[] encodedVlm = encoder.encodeUnified(tokens, statsVlm);
                totalUnifiedBytes += encodedVlm.length;

                if (i == 0) {
                    RansDecoder decoder = new RansDecoder(TEST_STATE_BITS);
                    byte[] decoded0 = decoder.decode(encoded0, data.length, stats0);
                    
                    List<Integer> decodedTokens = decoder.decodeUnified(encodedVlm, tokens.size(), statsVlm);
                    byte[] decodedVlm = vlmTable.detokenize(decodedTokens);
                    
                    if (!Arrays.equals(data, decoded0) || !Arrays.equals(data, decodedVlm)) {
                        throw new RuntimeException("Unified VLM validation failed!");
                    }
                }
            }

            System.out.printf("Len: %5d | rANS(O0): %7.2f B | rANS(VLM): %7.2f B | Improvement: %5.1f%%\n",
                    len, (double)totalActualBytes / iterations, (double)totalUnifiedBytes / iterations,
                    (1.0 - (double)totalUnifiedBytes / totalActualBytes) * 100.0);
        }
    }


    private static void runSharedTableBenchmark() {
        System.out.println("\n--- Shared Table Benchmark (Specific Distribution) ---");
        System.out.println("Distribution: 10 symbols @ 10x, 246 symbols @ 1x");
        
        int precision = 12;
        int iterations = 1000;
        int[] lengths = {10, 30, 50, 100, 200, 1000};

        // 1. 预先建立共享频率表
        SymbolStats sharedStats = new SymbolStats(precision);
        int[] customFreqs = new int[256];
        for (int i = 0; i < 10; i++) customFreqs[i] = 10;
        for (int i = 10; i < 256; i++) customFreqs[i] = 1;
        
        // 填充频率
        byte[] trainingData = new byte[346];
        int idx = 0;
        for (int i = 0; i < 256; i++) {
            for (int j = 0; j < customFreqs[i]; j++) trainingData[idx++] = (byte)i;
        }
        sharedStats.update(trainingData);
        sharedStats.normalize();

        // 2. 哈夫曼编码（基于归一化后的频率表，确保模型一致）
        long huffmanBitsPerSymbol = HuffmanEncoder.calculateCompressedBits(sharedStats.getFrequencies());
        double avgHuffmanBits = (double) huffmanBitsPerSymbol / sharedStats.getTotalFreq();

        for (int len : lengths) {
            double totalTheoreticalBytes = 0;
            long totalActualBytes = 0;
            double totalHuffmanBytes = 0;

            for (int i = 0; i < iterations; i++) {
                // 生成符合该分布的随机数据
                byte[] data = new byte[len];
                for (int j = 0; j < len; j++) {
                    int r = (int)(Math.random() * 346);
                    if (r < 100) data[j] = (byte)(r / 10); // 0-9
                    else data[j] = (byte)(10 + (r - 100)); // 10-255
                }

                double entropy = calculateEntropy(sharedStats);
                totalTheoreticalBytes += (entropy * len) / 8.0;

                RansEncoder encoder = new RansEncoder(TEST_STATE_BITS);
                byte[] encoded = encoder.encode(data, sharedStats);
                totalActualBytes += encoded.length;
                
                // 哈夫曼字节数计算
                totalHuffmanBytes += (avgHuffmanBits * len + 7) / 8.0;

                if (i == 0) {
                    RansDecoder decoder = new RansDecoder(TEST_STATE_BITS);
                    byte[] decoded = decoder.decode(encoded, data.length, sharedStats);
                    if (!Arrays.equals(data, decoded)) throw new RuntimeException("Shared table validation failed!");
                }
            }

            System.out.printf("Len: %5d | Entropy: %7.2f B | rANS: %7.2f B | Huffman: %7.2f B\n",
                    len, totalTheoreticalBytes / iterations, (double)totalActualBytes / iterations, totalHuffmanBytes / iterations);
        }
    }

    private static void testSingleString() {
        System.out.println("\nTesting single string...");
        String input = "banana";
        byte[] data = input.getBytes();
        
        SymbolStats stats = new SymbolStats(12);
        stats.update(data);
        stats.normalize();

        RansEncoder encoder = new RansEncoder(TEST_STATE_BITS);
        byte[] encoded = encoder.encode(data, stats);

        RansDecoder decoder = new RansDecoder(TEST_STATE_BITS);
        byte[] decoded = decoder.decode(encoded, data.length, stats);

        if (!Arrays.equals(data, decoded)) {
            throw new RuntimeException("Single string test failed!");
        }
        System.out.println("Passed. " + data.length + " -> " + encoded.length + " bytes");
    }

    private static void testSharedStats() {
        System.out.println("Testing shared stats...");
        String s1 = "hello world";
        String s2 = "hello rANS";
        byte[] d1 = s1.getBytes();
        byte[] d2 = s2.getBytes();

        SymbolStats stats = new SymbolStats(12);
        stats.update(d1);
        stats.update(d2);
        stats.normalize();

        RansEncoder encoder = new RansEncoder(TEST_STATE_BITS);
        byte[] e1 = encoder.encode(d1, stats);
        byte[] e2 = encoder.encode(d2, stats);

        RansDecoder decoder = new RansDecoder(TEST_STATE_BITS);
        byte[] dec1 = decoder.decode(e1, d1.length, stats);
        byte[] dec2 = decoder.decode(e2, d2.length, stats);

        if (!Arrays.equals(d1, dec1) || !Arrays.equals(d2, dec2)) {
            throw new RuntimeException("Shared stats test failed!");
        }
        System.out.println("Passed.");
    }

    private static void testDifferentPrecision() {
        System.out.println("Testing different precisions...");
        String input = "The quick brown fox jumps over the lazy dog";
        byte[] data = input.getBytes();

        for (int p = 8; p <= 16; p += 2) {
            SymbolStats stats = new SymbolStats(p);
            stats.update(data);
            stats.normalize();

            RansEncoder encoder = new RansEncoder(TEST_STATE_BITS);
            byte[] encoded = encoder.encode(data, stats);

            RansDecoder decoder = new RansDecoder(TEST_STATE_BITS);
            byte[] decoded = decoder.decode(encoded, data.length, stats);

            if (!Arrays.equals(data, decoded)) {
                throw new RuntimeException("Precision test failed for p=" + p);
            }
            System.out.println("Precision " + p + " passed. Size: " + encoded.length);
        }
    }

    @FunctionalInterface
    interface DataGenerator {
        byte[] generate(int length);
    }

    private static void runBenchmarks(String title, DataGenerator generator) {
        System.out.println("\n--- " + title + " (1000 iterations) ---");
        int[] lengths = {10, 30, 50, 100, 200, 1000};
        int precision = 8;
        int iterations = 1000;

        for (int len : lengths) {
            double totalTheoreticalBytes = 0;
            long totalActualBytes = 0;
            long totalOriginalBytes = 0;
            long totalHuffmanBytes = 0;

            for (int i = 0; i < iterations; i++) {
                byte[] data = generator.generate(len);
                SymbolStats stats = new SymbolStats(precision);
                stats.update(data);
                
                // 哈夫曼编码计算（基于原始频率）
                long huffmanBits = HuffmanEncoder.calculateCompressedBits(stats.getFrequencies());
                totalHuffmanBytes += (huffmanBits + 7) / 8;

                stats.normalize();

                double entropy = calculateEntropy(stats);
                totalTheoreticalBytes += (entropy * len) / 8.0;

                RansEncoder encoder = new RansEncoder(TEST_STATE_BITS);
                byte[] encoded = encoder.encode(data, stats);
                totalActualBytes += encoded.length;
                totalOriginalBytes += len;

                // 验证正确性
                if (i == 0) {
                    RansDecoder decoder = new RansDecoder(TEST_STATE_BITS);
                    byte[] decoded = decoder.decode(encoded, data.length, stats);
                    if (!Arrays.equals(data, decoded)) {
                        throw new RuntimeException("Validation failed!");
                    }
                }
            }

            double avgTheoretical = totalTheoreticalBytes / iterations;
            double avgActual = (double) totalActualBytes / iterations;
            double avgHuffman = (double) totalHuffmanBytes / iterations;

            System.out.printf("Len: %5d | Entropy: %7.2f B | rANS: %7.2f B | Huffman: %7.2f B\n",
                    len, avgTheoretical, avgActual, avgHuffman);
        }
    }

    private static byte[] generateUniformData(int length) {
        byte[] data = new byte[length];
        for (int i = 0; i < length; i++) {
            data[i] = (byte) (Math.random() * 256);
        }
        return data;
    }

    private static byte[] generateSkewedData(int length) {
        byte[] data = new byte[length];
        for (int i = 0; i < length; i++) {
            double r = Math.random();
            if (r < 0.5) data[i] = 'a';
            else if (r < 0.8) data[i] = 'b';
            else data[i] = (byte) ('c' + (int)(Math.random() * 23));
        }
        return data;
    }

    private static byte[] generatePatternData(int length) {
        byte[] data = new byte[length];
        byte[] pattern = "ABCDE12345".getBytes();
        for (int i = 0; i < length; i++) {
            data[i] = pattern[i % pattern.length];
        }
        return data;
    }

    private static double calculateEntropy(SymbolStats stats) {
        double entropy = 0;
        int total = stats.getTotalFreq();
        for (int i = 0; i < 256; i++) {
            int f = stats.getFreq(i);
            if (f > 0) {
                double p = (double) f / total;
                entropy -= p * (Math.log(p) / Math.log(2));
            }
        }
        return entropy;
    }
}
