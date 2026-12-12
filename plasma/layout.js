// Plasma desktop layout: a floating dock at the bottom, a slim bar at the top, and the Depth
// wallpaper. Applied by plasma/apply.sh through plasmashell's scripting interface.
// Replaces every existing panel.
panels().forEach(function (p) { p.remove(); });

// Bottom: floating dock, only as wide as its icons, gets out of the way of windows
var dock = new Panel;
dock.location = "bottom";
dock.height = 52;
dock.lengthMode = "fit";
dock.alignment = "center";
dock.floating = true;
dock.hiding = "dodgewindows";
var launcher = dock.addWidget("org.kde.plasma.kickoff");
launcher.currentConfigGroup = ["General"];
launcher.writeConfig("icon", "start-here");
var tasks = dock.addWidget("org.kde.plasma.icontasks");
tasks.currentConfigGroup = ["General"];
tasks.writeConfig("fill", false);
tasks.writeConfig("launchers", [
    "applications:systemsettings.desktop",
    "applications:org.kde.discover.desktop",
    "preferred://filemanager",
    "preferred://browser",
    "applications:org.kde.konsole.desktop"
].join(","));

// Top: full-width bar with desktops on the left, the clock in the middle, the tray on the right
var bar = new Panel;
bar.location = "top";
bar.height = 30;
bar.lengthMode = "fill";
bar.floating = false;
bar.hiding = "none";
bar.addWidget("org.kde.plasma.pager");
bar.addWidget("org.kde.plasma.panelspacer");
var clock = bar.addWidget("org.kde.plasma.digitalclock");
clock.currentConfigGroup = ["Appearance"];
clock.writeConfig("dateDisplayFormat", 1);
bar.addWidget("org.kde.plasma.panelspacer");
bar.addWidget("org.kde.plasma.systemtray");

// Wallpaper: the Depth plugin, if it is installed (github.com/bkovaluk/plasma-depth-wallpaper)
if (knownWallpaperPlugins().hasOwnProperty("com.depthclock.wallpaper")) {
    desktops().forEach(function (d) {
        d.wallpaperPlugin = "com.depthclock.wallpaper";
        d.currentConfigGroup = ["Wallpaper", "com.depthclock.wallpaper", "General"];
        d.writeConfig("IntervalMinutes", 15);
        d.writeConfig("DepthPercent", 100);
        d.writeConfig("Motion", true);
        d.writeConfig("WeatherFx", true);
        d.writeConfig("DayNight", true);
        d.reloadConfig();
    });
}
