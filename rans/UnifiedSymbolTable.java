package rans;

import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;
import java.util.Map;

/**
 * UnifiedSymbolTable 实现了统一的变长符号模型 (VLM)。
 * 它使用 Trie 树存储 1 字节及多字节符号，并共享同一个频率表。
 */
public class UnifiedSymbolTable {
    private static class Node {
        int symbolId = -1;
        int length = 0;
        Map<Byte, Node> children;

        Node getChild(byte b) {
            if (children == null) children = new HashMap<>();
            return children.computeIfAbsent(b, k -> new Node());
        }
    }

    private final Node root = new Node();
    private final Map<Integer, byte[]> idToBytes = new HashMap<>();
    private final int precision;
    private final int maxSymbolLength;
    private int nextId = 0;

    public UnifiedSymbolTable(int precision, int maxSymbolLength) {
        this.precision = precision;
        this.maxSymbolLength = maxSymbolLength;
        // 初始化 0-255 的单字节符号
        for (int i = 0; i < 256; i++) {
            addSymbol(new byte[]{(byte) i});
        }
    }

    private void addSymbol(byte[] bytes) {
        Node current = root;
        for (byte b : bytes) {
            current = current.getChild(b);
        }
        if (current.symbolId == -1) {
            current.symbolId = nextId++;
            current.length = bytes.length;
            idToBytes.put(current.symbolId, bytes.clone());
        }
    }

    /**
     * 从数据中自动发现高频子串并加入符号表。
     */
    public void buildFromData(byte[] data, int maxSymbols) {
        // 简单的 N-gram 统计逻辑
        Map<String, Integer> counts = new HashMap<>();
        for (int len = 2; len <= maxSymbolLength; len++) {
            for (int i = 0; i <= data.length - len; i++) {
                String s = new String(data, i, len);
                counts.put(s, counts.getOrDefault(s, 0) + 1);
            }
        }

        // 选取频率最高的子串加入符号表
        counts.entrySet().stream()
            .filter(e -> e.getValue() > 2) // 至少出现 3 次
            .sorted((a, b) -> b.getValue().compareTo(a.getValue()))
            .limit(maxSymbols - 256)
            .forEach(e -> addSymbol(e.getKey().getBytes()));
    }

    /**
     * 贪婪分词：将字节数组切分为符号 ID 序列。
     */
    public List<Integer> tokenize(byte[] data) {
        List<Integer> tokens = new ArrayList<>();
        int i = 0;
        while (i < data.length) {
            Node current = root;
            Node bestMatch = null;
            int matchLen = 0;

            // 在 Trie 中寻找最长匹配
            for (int j = i; j < data.length && j < i + maxSymbolLength; j++) {
                if (current.children == null || !current.children.containsKey(data[j])) break;
                current = current.children.get(data[j]);
                if (current.symbolId != -1) {
                    bestMatch = current;
                    matchLen = j - i + 1;
                }
            }

            if (bestMatch != null) {
                tokens.add(bestMatch.symbolId);
                i += matchLen;
            } else {
                // 理论上不会发生，因为 0-255 已经初始化
                tokens.add(data[i] & 0xFF);
                i++;
            }
        }
        return tokens;
    }

    /**
     * 还原字节数组。
     */
    public byte[] detokenize(List<Integer> tokens) {
        int totalLen = 0;
        for (int id : tokens) totalLen += idToBytes.get(id).length;
        byte[] result = new byte[totalLen];
        int pos = 0;
        for (int id : tokens) {
            byte[] b = idToBytes.get(id);
            System.arraycopy(b, 0, result, pos, b.length);
            pos += b.length;
        }
        return result;
    }

    /**
     * 为分词后的结果生成 SymbolStats。
     */
    public SymbolStats getStats(List<Integer> tokens) {
        SymbolStats stats = new SymbolStats(precision, nextId);
        for (int id : tokens) {
            stats.updateSymbol(id, 1);
        }
        stats.normalize();
        return stats;
    }

    public int getAlphabetSize() {
        return nextId;
    }

    public int getPrecision() {
        return precision;
    }
}
