# openEuler 本机模型推理可行性检查

本检查只评估资源可行性，没有在 openEuler VM 中加载模型，避免在明显资源不足时触发 OOM。

## 当前环境

- OS：openEuler 24.03-LTS-SP3
- 运行形态：Hyper-V VM
- 可见内存：约 3.3 GiB
- CPU：2 cores
- GPU：未记录 NVIDIA GPU
- 模型 artifact：Llama 3.1-8B Instruct GGUF Q4_K_M
- GGUF 文件大小：约 4.92 GB
- 模型 artifact SHA256：`7b064f5842bf9532c91456deda288a1b672397a54fa729aa665952863033557c`

## 结论

当前 openEuler VM 约 3.3 GiB 内存，低于 GGUF 文件大小，也没有为 llama.cpp 运行时 KV cache、上下文窗口、allocator 和系统进程预留空间。Llama 3.1-8B Q4_K_M 在该资源下无法可靠本地加载。

因此本次没有执行 native inference test。M10 openEuler 复现采用的是 openEuler Runner + 同一远程 llama.cpp OpenAI-compatible 服务，验证 Runner、协议栈、Parser、Sandbox、tokenizer、公开计量和评测结果跨平台一致。

## 未来补测条件

若要补充 openEuler 本机推理验证，需要：

1. 资源充足的 openEuler 主机或 VM；
2. 可容纳模型文件、KV cache 和系统余量的内存；
3. 同一 GGUF artifact SHA256；
4. 同一 tokenizer metadata hash；
5. 同一 formal freeze、Spec 和 task plan；
6. 新的独立 native-inference result directory，不能覆盖已有 Windows/openEuler Runner 结果。

不得换用更小模型后声称复现同一 M10 正式实验。
