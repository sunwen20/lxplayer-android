package com.local.lxplayer;

/** QuickJS 只能把 Java 侧能力绑定成 interface，所以单独声明这个接口。 */
public interface LxBridge {
    String httpSync(String json) throws Exception;
    String md5(String s);
    String randBytes(int n);
    String aes(boolean enc, String dataB64, String mode, String keyB64, String ivB64);
    String rsa(String dataB64, String key);
}
