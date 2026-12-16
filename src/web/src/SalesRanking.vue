<script setup lang="ts">
import { ref, watch } from "vue";
import { api, date } from "./api";

interface Snapshot {
  asOfMs: string;
  demo: boolean;
  items: Array<{
    rank: number;
    goodsId: string;
    imageUrl: string;
    title: string;
    soldUnits: string;
    inStock: boolean;
  }>;
}

const days = ref(7);
const version = ref(0);
const ranking = ref<Snapshot>();
const failed = ref(false);

/** 切换周期或离开目录时丢弃旧请求，避免把周榜展示为月榜。 */
watch([days, version], async ([period], _, cleanup) => {
  const controller = new AbortController();
  cleanup(() => controller.abort());
  ranking.value = undefined;
  failed.value = false;
  try {
    const snapshot = await api<Snapshot>(
      `/api/goods/rankings?window=${period}d&limit=10`, null, undefined, "GET", controller.signal,
    );
    if (!controller.signal.aborted) ranking.value = snapshot;
  } catch {
    if (!controller.signal.aborted) failed.value = true;
  }
}, { immediate: true });
</script>

<template>
  <section class="ranking" aria-label="全站销量榜">
    <header>
      <h2>{{ ranking?.demo ? '演示销量榜' : '全站销量榜' }}</h2>
      <div>
        <button v-for="period in [7, 30]" :key="period" :aria-pressed="days === period"
          @click="days = period">近 {{ period }} 天</button>
      </div>
    </header>
    <div aria-live="polite">
      <p v-if="failed">榜单暂不可用。<button class="underlink" @click="version++">重试</button></p>
      <p v-else-if="!ranking">正在加载销量榜…</p>
      <p v-else-if="!ranking.items.length">近 {{ days }} 天暂无上榜鞋款。</p>
      <template v-else>
        <ol>
          <li v-for="item in ranking.items" :key="item.goodsId">
            <a :href="`#/product/${item.goodsId}`">
              <strong>{{ String(item.rank).padStart(2, "0") }}</strong>
              <img v-if="item.imageUrl" :src="item.imageUrl" alt="" loading="lazy" />
              <span>{{ item.title }}<small>售出 {{ item.soldUnits }} 双{{ item.inStock ? "" : " · 已售罄" }}</small></span>
            </a>
          </li>
        </ol>
        <p>按同款各尺码合计 · 更新于 {{ date(ranking.asOfMs) }}</p>
      </template>
    </div>
  </section>
</template>

<style scoped>
.ranking { margin-bottom: 28px; padding: 18px 0; border-block: 1px solid #ddd; }
header, a { display: flex; align-items: center; gap: 12px; }
header { justify-content: space-between; flex-wrap: wrap; }
h2 { font-size: 21px; font-weight: 800; }
header button { padding: 10px 15px; border-radius: 24px; font-size: 14px; }
button[aria-pressed="true"] { background: #111; color: white; }
ol { display: flex; gap: 12px; overflow-x: auto; padding: 12px 0; scroll-snap-type: x proximity; }
li { flex: 0 0 min(305px, 88%); scroll-snap-align: start; }
a { height: 100%; padding: 12px; background: #f5f5f5; font-weight: 600; overflow-wrap: anywhere; }
a:hover span { text-decoration: underline; }
strong { font-size: 25px; font-style: italic; }
img { width: 76px; height: 72px; object-fit: contain; mix-blend-mode: multiply; }
small, p { display: block; margin-top: 6px; font-weight: 400; font-size: 13px; color: #555; }
</style>
