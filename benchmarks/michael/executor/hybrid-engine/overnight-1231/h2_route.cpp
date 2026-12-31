// H2: Nano routing skew from real agent sessions (hybrid-engine phase 1, tune mode).
// Teacher-forces corpus segments through llama.cpp and counts, per MoE layer, which experts the router selects
// (the per-layer "ffn_moe_topk-<il>" graph tensor: int32 [n_expert_used, n_tokens]), split by segment kind:
// "gen" (text the model itself generated: decode-like) and "ctx" (prompts/tool results: prefill-like).
// usage: h2_route MODEL.gguf OUT.json MAX_TOKENS_PER_FILE CHUNK FILE.jsonl...
// Each FILE.jsonl line: {"k":"gen"|"ctx","t":"text"}. Writes {"layers":{il:{"gen":[counts x n_expert],"ctx":[...]}}, "tokens":{...}}.
#include "llama.h"
#include "ggml-backend.h"
#include <cstdio>
#include <cstring>
#include <fstream>
#include <map>
#include <string>
#include <vector>

static std::map<int, std::vector<long>> g_counts[2];  // [kind][layer] -> per-expert counts
static int g_kind = 0;
static long g_tok[2];
static std::vector<int32_t> g_buf;

static bool cb(struct ggml_tensor* t, bool ask, void*) {
    if (strncmp(t->name, "ffn_moe_topk-", 13) != 0) return false;
    if (ask) return true;
    int il = atoi(t->name + 13);
    size_t n = ggml_nelements(t);
    g_buf.resize(n);
    ggml_backend_tensor_get(t, g_buf.data(), 0, n * sizeof(int32_t));
    auto& v = g_counts[g_kind][il];
    for (size_t i = 0; i < n; i++) { int e = g_buf[i]; if (e >= 0) { if ((size_t)e >= v.size()) v.resize(e + 1, 0); v[e]++; } }
    return true;
}

static std::string jstr(const std::string& line, const char* key) {  // minimal JSON string field extractor ("t" may hold escapes)
    std::string k = std::string("\"") + key + "\":\"";
    size_t p = line.find(k); if (p == std::string::npos) return "";
    p += k.size(); std::string out;
    for (; p < line.size(); p++) {
        char c = line[p];
        if (c == '"') break;
        if (c == '\\' && p + 1 < line.size()) {
            char d = line[++p];
            if (d == 'n') out += '\n'; else if (d == 't') out += '\t'; else if (d == 'r') out += '\r';
            else if (d == 'u' && p + 4 < line.size()) {
                unsigned cp = strtoul(line.substr(p + 1, 4).c_str(), nullptr, 16); p += 4;
                if (cp < 0x80) out += (char)cp; else if (cp < 0x800) { out += (char)(0xC0 | (cp >> 6)); out += (char)(0x80 | (cp & 0x3F)); }
                else { out += (char)(0xE0 | (cp >> 12)); out += (char)(0x80 | ((cp >> 6) & 0x3F)); out += (char)(0x80 | (cp & 0x3F)); }
            } else out += d;
        } else out += c;
    }
    return out;
}

int main(int argc, char** argv) {
    if (argc < 6) { fprintf(stderr, "usage: h2_route MODEL OUT MAX_TOKENS_PER_FILE CHUNK FILES...\n"); return 1; }
    const char* model_path = argv[1]; const char* out_path = argv[2];
    long max_per_file = atol(argv[3]); int chunk = atoi(argv[4]);
    llama_backend_init();
    auto mp = llama_model_default_params(); mp.n_gpu_layers = 999;
    llama_model* model = llama_model_load_from_file(model_path, mp);
    if (!model) { fprintf(stderr, "load failed\n"); return 1; }
    const llama_vocab* vocab = llama_model_get_vocab(model);
    auto cp = llama_context_default_params(); cp.n_ctx = chunk; cp.n_batch = 512; cp.n_ubatch = 512;
    cp.cb_eval = cb; cp.cb_eval_user_data = nullptr;
    llama_context* ctx = llama_init_from_model(model, cp);
    if (!ctx) { fprintf(stderr, "ctx failed\n"); return 1; }
    for (int fi = 5; fi < argc; fi++) {
        std::ifstream in(argv[fi]); std::string line; long used = 0; int pos = 0;
        llama_memory_clear(llama_get_memory(ctx), true);
        while (std::getline(in, line) && used < max_per_file) {
            int kind = jstr(line, "k") == "gen" ? 0 : 1; std::string text = jstr(line, "t");
            if (text.empty()) continue;
            std::vector<llama_token> toks(text.size() + 16);
            int n = llama_tokenize(vocab, text.c_str(), (int)text.size(), toks.data(), (int)toks.size(), false, true);
            if (n < 0) { toks.resize(-n); n = llama_tokenize(vocab, text.c_str(), (int)text.size(), toks.data(), (int)toks.size(), false, true); }
            toks.resize(std::max(0, n));
            if ((long)toks.size() > max_per_file - used) toks.resize(max_per_file - used);
            for (size_t off = 0; off < toks.size(); off += 512) {
                int m = (int)std::min<size_t>(512, toks.size() - off);
                if (pos + m > chunk) { llama_memory_clear(llama_get_memory(ctx), true); pos = 0; }  // fresh window (teacher forcing per chunk)
                llama_batch b = llama_batch_init(m, 0, 1);
                for (int i = 0; i < m; i++) { b.token[i] = toks[off + i]; b.pos[i] = pos + i; b.n_seq_id[i] = 1; b.seq_id[i][0] = 0; b.logits[i] = 0; }
                b.n_tokens = m; b.logits[m - 1] = 1;
                g_kind = kind;
                if (llama_decode(ctx, b) != 0) { fprintf(stderr, "decode failed in %s\n", argv[fi]); llama_batch_free(b); break; }
                llama_batch_free(b); pos += m; g_tok[kind] += m; used += m;
            }
        }
        fprintf(stderr, "file %d/%d %s tokens %ld (gen %ld ctx %ld)\n", fi - 4, argc - 5, argv[fi], used, g_tok[0], g_tok[1]);
    }
    FILE* f = fopen(out_path, "w");
    fprintf(f, "{\"tokens\":{\"gen\":%ld,\"ctx\":%ld},\"layers\":{", g_tok[0], g_tok[1]);
    bool first = true;
    std::map<int, int> layers; for (int k = 0; k < 2; k++) for (auto& kv : g_counts[k]) layers[kv.first] = 1;
    for (auto& L : layers) {
        fprintf(f, "%s\"%d\":{", first ? "" : ",", L.first); first = false;
        for (int k = 0; k < 2; k++) {
            fprintf(f, "%s\"%s\":[", k ? "," : "", k ? "ctx" : "gen");
            auto& v = g_counts[k][L.first];
            for (size_t i = 0; i < v.size(); i++) fprintf(f, "%s%ld", i ? "," : "", v[i]);
            fprintf(f, "]");
        }
        fprintf(f, "}");
    }
    fprintf(f, "}}\n"); fclose(f);
    llama_free(ctx); llama_model_free(model); llama_backend_free();
    return 0;
}
