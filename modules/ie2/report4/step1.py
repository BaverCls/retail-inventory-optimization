from sim import *
print("t_start",t_start,"visits",len(test_visits),"HOR days",round(HOR,2), "C",C_SLOTS)
# 1) replicate IE-1 knapsack with nominal capacity
v_plan=4.375; v_test=len(test_visits)/13
for v in (v_plan, v_test):
    V=value_table(v, P.cap); vd,kd=dp(V,C_SLOTS); vg,kg=greedy(V,C_SLOTS)
    vo=sum(V[i,k] for i,k in enumerate(P.obs_slots))
    print(f"v={v:.2f} obs={vo:.2f} dp={vd:.2f} greedy={vg:.2f} same={np.all(kd==kg)}")
# 2) demand reconstruction
print("observed sales",sold.sum(),"reconstructed demand",round(dem.sum(),1),"censored product-intervals",cens.sum(),"/",cens.size)
print(pd.DataFrame({"name":P.name,"rate/day":r,"sold":sold.sum(0),"dem":dem.sum(0).round(1),"cens":cens.sum(0)},index=pids).sort_values("dem",ascending=False).head(10).round(2))
print(P[["name","cap","phys_ratio","cap_phys"]].round(2).to_string())
