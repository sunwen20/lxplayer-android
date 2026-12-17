package com.local.lxplayer;

import android.content.BroadcastReceiver;
import android.content.Context;
import android.content.Intent;
import android.content.SharedPreferences;

/** 开机自启：只在设置里打开开关后才拉起界面。 */
public class BootReceiver extends BroadcastReceiver {

    @Override
    public void onReceive(Context c, Intent i) {
        if (c == null || i == null) return;
        String a = i.getAction();
        if (!Intent.ACTION_BOOT_COMPLETED.equals(a)
                && !"android.intent.action.QUICKBOOT_POWERON".equals(a)
                && !"com.htc.intent.action.QUICKBOOT_POWERON".equals(a)) {
            return;
        }
        SharedPreferences p = c.getSharedPreferences("lx", Context.MODE_PRIVATE);
        if (!p.getBoolean("bootStart", false)) return;
        try {
            Intent t = new Intent(c, MainActivity.class);
            t.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK);
            t.putExtra("fromBoot", true);
            c.startActivity(t);
        } catch (Throwable ignored) {
        }
    }
}
