package rans;

import java.util.PriorityQueue;

/**
 * HuffmanEncoder 用于计算哈夫曼编码的压缩长度，用于与 rANS 进行对比。
 */
public class HuffmanEncoder {
    
    private static class Node implements Comparable<Node> {
        int symbol;
        int freq;
        Node left, right;

        Node(int symbol, int freq) {
            this.symbol = symbol;
            this.freq = freq;
        }

        boolean isLeaf() {
            return left == null && right == null;
        }

        @Override
        public int compareTo(Node other) {
            return this.freq - other.freq;
        }
    }

    /**
     * 计算给定频率表下，哈夫曼编码的总比特数。
     */
    public static long calculateCompressedBits(int[] frequencies) {
        PriorityQueue<Node> pq = new PriorityQueue<>();
        for (int i = 0; i < frequencies.length; i++) {
            if (frequencies[i] > 0) {
                pq.add(new Node(i, frequencies[i]));
            }
        }

        if (pq.isEmpty()) return 0;
        if (pq.size() == 1) return pq.peek().freq; // 只有一个符号，每个符号 1 bit

        while (pq.size() > 1) {
            Node left = pq.poll();
            Node right = pq.poll();
            Node parent = new Node(-1, left.freq + right.freq);
            parent.left = left;
            parent.right = right;
            pq.add(parent);
        }

        Node root = pq.poll();
        int[] bitLengths = new int[256];
        calculateBitLengths(root, 0, bitLengths);

        long totalBits = 0;
        for (int i = 0; i < 256; i++) {
            if (frequencies[i] > 0) {
                totalBits += (long) frequencies[i] * bitLengths[i];
            }
        }
        return totalBits;
    }

    private static void calculateBitLengths(Node node, int depth, int[] bitLengths) {
        if (node.isLeaf()) {
            bitLengths[node.symbol & 0xFF] = depth;
            return;
        }
        calculateBitLengths(node.left, depth + 1, bitLengths);
        calculateBitLengths(node.right, depth + 1, bitLengths);
    }
}
