import numpy as np, torch
dev = 'mps'
def put(d):
    x = torch.from_numpy(d.astype(np.float32)).to(dev)
    return (x / x.norm(dim=1, keepdim=True)).half()
def match(a, b, ratio=.8, maxd=.7, step=4096):
    """Mutual best matches that beat the second best; a and b are unit descriptors in half precision."""
    best = torch.full((len(b),), -1., device=dev, dtype=torch.float16); arg = torch.zeros(len(b), device=dev, dtype=torch.long)
    first, second = [], []
    for s0 in range(0, len(a), step):
        s = a[s0:s0 + step] @ b.T
        m, j = s.max(0)
        up = m > best; best = torch.where(up, m, best); arg = torch.where(up, j + s0, arg)
        v1, i1 = s.max(1)
        s.scatter_(1, i1[:, None], -1.)
        i2 = s.argmax(1)
        first.append(i1); second.append(i2)
        del s
    i1, i2 = torch.cat(first), torch.cat(second)
    q = torch.arange(len(a), device=dev)
    k = arg[i1] == q
    f = a[k].float(); g1 = b[i1[k]].float(); g2 = b[i2[k]].float()
    d1 = torch.acos((f * g1).sum(1).clamp(-1, 1)); d2 = torch.acos((f * g2).sum(1).clamp(-1, 1))
    ok = (d1 < ratio * d2) & (d1 < maxd)
    return torch.stack([q[k][ok], i1[k][ok]], 1).cpu().numpy()
