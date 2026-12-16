package com.local.lxplayer;

public class Track {
    public String title = "";
    public String artist = "";
    public String album = "";
    public String interval = "";
    public String source = "";
    public String songmid = "";
    public String path = "";
    public String lrcPath = "";
    public String pic = "";
    public boolean online = false;

    public String display() {
        return artist == null || artist.length() == 0 ? title : artist + " - " + title;
    }
}
