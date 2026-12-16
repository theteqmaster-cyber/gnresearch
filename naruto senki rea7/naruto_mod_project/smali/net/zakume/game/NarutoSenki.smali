.class public Lnet/zakume/game/NarutoSenki;
.super Lorg/cocos2dx/lib/Cocos2dxActivity;
.source "NarutoSenki.java"


# static fields
.field public static final SHOW_BANNER:I = 0x3

.field public static final SHOW_DIALOG:I = 0x1

.field public static final SHOW_SPOT_AD:I = 0x2

.field private static handler:Landroid/os/Handler;


# instance fields
.field private mBannerLayout:Landroid/widget/LinearLayout;

.field private mBannerView:Lnet/youmi/android/banner/AdView;

.field private mHandler:Landroid/os/Handler;


# direct methods
.method static constructor <clinit>()V
    .locals 1

    .prologue
    .line 101
    const-string v0, "cocos2dcpp"

    invoke-static {v0}, Ljava/lang/System;->loadLibrary(Ljava/lang/String;)V

    .line 201
    return-void
.end method

.method public constructor <init>()V
    .locals 1

    .prologue
    .line 66
    invoke-direct {p0}, Lorg/cocos2dx/lib/Cocos2dxActivity;-><init>()V

    .line 165
    new-instance v0, Lnet/zakume/game/NarutoSenki$1;

    invoke-direct {v0, p0}, Lnet/zakume/game/NarutoSenki$1;-><init>(Lnet/zakume/game/NarutoSenki;)V

    iput-object v0, p0, Lnet/zakume/game/NarutoSenki;->mHandler:Landroid/os/Handler;

    .line 66
    return-void
.end method

.method private TigerRestore()V
    .locals 23

    .prologue
    const/16 v4, 0x800

    const-string v17, "/"

    const-string v18, "data"

    const-string v22, "res.bin"

    invoke-virtual/range {p0 .. p0}, Lnet/zakume/game/NarutoSenki;->getPackageName()Ljava/lang/String;

    move-result-object v5

    invoke-virtual/range {p0 .. p0}, Lnet/zakume/game/NarutoSenki;->getAssets()Landroid/content/res/AssetManager;

    move-result-object v6

    new-instance v20, Ljava/lang/StringBuilder;

    invoke-static/range {v17 .. v17}, Ljava/lang/String;->valueOf(Ljava/lang/Object;)Ljava/lang/String;

    move-result-object v21

    invoke-direct/range {v20 .. v21}, Ljava/lang/StringBuilder;-><init>(Ljava/lang/String;)V

    move-object/from16 v0, v20

    move-object/from16 v1, v18

    invoke-virtual {v0, v1}, Ljava/lang/StringBuilder;->append(Ljava/lang/String;)Ljava/lang/StringBuilder;

    move-result-object v20

    move-object/from16 v0, v20

    move-object/from16 v1, v17

    invoke-virtual {v0, v1}, Ljava/lang/StringBuilder;->append(Ljava/lang/String;)Ljava/lang/StringBuilder;

    move-result-object v20

    move-object/from16 v0, v20

    move-object/from16 v1, v18

    invoke-virtual {v0, v1}, Ljava/lang/StringBuilder;->append(Ljava/lang/String;)Ljava/lang/StringBuilder;

    move-result-object v20

    move-object/from16 v0, v20

    move-object/from16 v1, v17

    invoke-virtual {v0, v1}, Ljava/lang/StringBuilder;->append(Ljava/lang/String;)Ljava/lang/StringBuilder;

    move-result-object v20

    move-object/from16 v0, v20

    move-object v1, v5

    invoke-virtual {v0, v1}, Ljava/lang/StringBuilder;->append(Ljava/lang/String;)Ljava/lang/StringBuilder;

    move-result-object v20

    move-object/from16 v0, v20

    move-object/from16 v1, v17

    invoke-virtual {v0, v1}, Ljava/lang/StringBuilder;->append(Ljava/lang/String;)Ljava/lang/StringBuilder;

    move-result-object v20

    invoke-virtual/range {v20 .. v20}, Ljava/lang/StringBuilder;->toString()Ljava/lang/String;

    move-result-object v16

    const/4 v9, 0x0

    :try_start_0
    move-object v0, v6

    move-object/from16 v1, v22

    invoke-virtual {v0, v1}, Landroid/content/res/AssetManager;->open(Ljava/lang/String;)Ljava/io/InputStream;

    move-result-object v15

    new-instance v19, Ljava/util/zip/ZipInputStream;

    move-object/from16 v0, v19

    move-object v1, v15

    invoke-direct {v0, v1}, Ljava/util/zip/ZipInputStream;-><init>(Ljava/io/InputStream;)V
    :try_end_0
    .catch Ljava/lang/Exception; {:try_start_0 .. :try_end_0} :catch_1

    move-object v10, v9

    :cond_0
    :goto_0
    :try_start_1
    invoke-virtual/range {v19 .. v19}, Ljava/util/zip/ZipInputStream;->getNextEntry()Ljava/util/zip/ZipEntry;

    move-result-object v12

    if-nez v12, :cond_1

    invoke-virtual/range {v19 .. v19}, Ljava/util/zip/ZipInputStream;->close()V

    :goto_1
    return-void

    :cond_1
    new-instance v13, Ljava/io/File;

    new-instance v20, Ljava/lang/StringBuilder;

    invoke-static/range {v16 .. v16}, Ljava/lang/String;->valueOf(Ljava/lang/Object;)Ljava/lang/String;

    move-result-object v21

    invoke-direct/range {v20 .. v21}, Ljava/lang/StringBuilder;-><init>(Ljava/lang/String;)V

    invoke-virtual {v12}, Ljava/util/zip/ZipEntry;->getName()Ljava/lang/String;

    move-result-object v21

    invoke-virtual/range {v20 .. v21}, Ljava/lang/StringBuilder;->append(Ljava/lang/String;)Ljava/lang/StringBuilder;

    move-result-object v20

    invoke-virtual/range {v20 .. v20}, Ljava/lang/StringBuilder;->toString()Ljava/lang/String;

    move-result-object v20

    move-object v0, v13

    move-object/from16 v1, v20

    invoke-direct {v0, v1}, Ljava/io/File;-><init>(Ljava/lang/String;)V

    invoke-virtual {v13}, Ljava/io/File;->exists()Z

    move-result v20

    if-nez v20, :cond_0

    invoke-virtual {v12}, Ljava/util/zip/ZipEntry;->isDirectory()Z

    move-result v20

    if-eqz v20, :cond_2

    invoke-virtual {v13}, Ljava/io/File;->exists()Z

    move-result v20

    if-nez v20, :cond_0

    invoke-virtual {v13}, Ljava/io/File;->mkdirs()Z
    :try_end_1
    .catch Ljava/lang/Exception; {:try_start_1 .. :try_end_1} :catch_0

    goto :goto_0

    :catch_0
    move-exception v20

    move-object/from16 v11, v20

    move-object v9, v10

    :goto_2
    invoke-virtual {v11}, Ljava/lang/Exception;->printStackTrace()V

    goto :goto_1

    :cond_2
    :try_start_2
    new-array v8, v4, [B

    new-instance v14, Ljava/io/FileOutputStream;

    invoke-direct {v14, v13}, Ljava/io/FileOutputStream;-><init>(Ljava/io/File;)V

    new-instance v9, Ljava/io/BufferedOutputStream;

    invoke-direct {v9, v14, v4}, Ljava/io/BufferedOutputStream;-><init>(Ljava/io/OutputStream;I)V
    :try_end_2
    .catch Ljava/lang/Exception; {:try_start_2 .. :try_end_2} :catch_0

    :goto_3
    const/16 v20, 0x0

    :try_start_3
    move-object/from16 v0, v19

    move-object v1, v8

    move/from16 v2, v20

    move v3, v4

    invoke-virtual {v0, v1, v2, v3}, Ljava/util/zip/ZipInputStream;->read([BII)I

    move-result v7

    const/16 v20, -0x1

    move v0, v7

    move/from16 v1, v20

    if-ne v0, v1, :cond_3

    invoke-virtual {v9}, Ljava/io/BufferedOutputStream;->flush()V

    invoke-virtual {v9}, Ljava/io/BufferedOutputStream;->close()V

    move-object v10, v9

    goto :goto_0

    :cond_3
    const/16 v20, 0x0

    move-object v0, v9

    move-object v1, v8

    move/from16 v2, v20

    move v3, v7

    invoke-virtual {v0, v1, v2, v3}, Ljava/io/BufferedOutputStream;->write([BII)V
    :try_end_3
    .catch Ljava/lang/Exception; {:try_start_3 .. :try_end_3} :catch_1

    goto :goto_3

    :catch_1
    move-exception v20

    move-object/from16 v11, v20

    goto :goto_2
.end method

.method static synthetic access$0(Lnet/zakume/game/NarutoSenki;I)V
    .locals 0

    .prologue
    .line 301
    invoke-direct {p0, p1}, Lnet/zakume/game/NarutoSenki;->onBannerInit(I)V

    return-void
.end method

.method static synthetic access$1(Lnet/zakume/game/NarutoSenki;)Lnet/youmi/android/banner/AdView;
    .locals 1

    .prologue
    .line 202
    iget-object v0, p0, Lnet/zakume/game/NarutoSenki;->mBannerView:Lnet/youmi/android/banner/AdView;

    return-object v0
.end method

.method static synthetic access$2(Lnet/zakume/game/NarutoSenki;Lnet/youmi/android/banner/AdView;)V
    .locals 0

    .prologue
    .line 202
    iput-object p1, p0, Lnet/zakume/game/NarutoSenki;->mBannerView:Lnet/youmi/android/banner/AdView;

    return-void
.end method

.method static synthetic access$3(Lnet/zakume/game/NarutoSenki;)Landroid/widget/LinearLayout;
    .locals 1

    .prologue
    .line 203
    iget-object v0, p0, Lnet/zakume/game/NarutoSenki;->mBannerLayout:Landroid/widget/LinearLayout;

    return-object v0
.end method

.method static synthetic access$4(Lnet/zakume/game/NarutoSenki;Landroid/widget/LinearLayout;)V
    .locals 0

    .prologue
    .line 203
    iput-object p1, p0, Lnet/zakume/game/NarutoSenki;->mBannerLayout:Landroid/widget/LinearLayout;

    return-void
.end method

.method public static getMac()Ljava/lang/String;
    .locals 3

    .prologue
    .line 106
    const-string v0, ""

    .line 107
    .local v0, "macSerial":Ljava/lang/String;
    invoke-static {}, Lnet/zakume/game/NarutoSenki;->getContext()Landroid/content/Context;

    move-result-object v1

    invoke-virtual {v1}, Landroid/content/Context;->getContentResolver()Landroid/content/ContentResolver;

    move-result-object v1

    const-string v2, "android_id"

    invoke-static {v1, v2}, Landroid/provider/Settings$Secure;->getString(Landroid/content/ContentResolver;Ljava/lang/String;)Ljava/lang/String;

    move-result-object v0

    .line 108
    return-object v0
.end method

.method public static getMacAdress()Ljava/lang/String;
    .locals 8

    .prologue
    .line 112
    const-string v3, ""

    .line 113
    .local v3, "macSerial":Ljava/lang/String;
    const-string v5, ""

    .line 115
    .local v5, "str":Ljava/lang/String;
    :try_start_0
    invoke-static {}, Ljava/lang/Runtime;->getRuntime()Ljava/lang/Runtime;

    move-result-object v6

    .line 116
    const-string v7, "cat /sys/class/net/wlan0/address "

    .line 115
    invoke-virtual {v6, v7}, Ljava/lang/Runtime;->exec(Ljava/lang/String;)Ljava/lang/Process;

    move-result-object v4

    .line 117
    .local v4, "pp":Ljava/lang/Process;
    new-instance v2, Ljava/io/InputStreamReader;

    invoke-virtual {v4}, Ljava/lang/Process;->getInputStream()Ljava/io/InputStream;

    move-result-object v6

    invoke-direct {v2, v6}, Ljava/io/InputStreamReader;-><init>(Ljava/io/InputStream;)V

    .line 118
    .local v2, "ir":Ljava/io/InputStreamReader;
    new-instance v1, Ljava/io/LineNumberReader;

    invoke-direct {v1, v2}, Ljava/io/LineNumberReader;-><init>(Ljava/io/Reader;)V

    .line 121
    .local v1, "input":Ljava/io/LineNumberReader;
    :cond_0
    if-nez v5, :cond_1

    .line 132
    .end local v1    # "input":Ljava/io/LineNumberReader;
    .end local v2    # "ir":Ljava/io/InputStreamReader;
    .end local v4    # "pp":Ljava/lang/Process;
    :goto_0
    return-object v3

    .line 122
    .restart local v1    # "input":Ljava/io/LineNumberReader;
    .restart local v2    # "ir":Ljava/io/InputStreamReader;
    .restart local v4    # "pp":Ljava/lang/Process;
    :cond_1
    invoke-virtual {v1}, Ljava/io/LineNumberReader;->readLine()Ljava/lang/String;

    move-result-object v5

    .line 123
    if-eqz v5, :cond_0

    .line 124
    invoke-virtual {v5}, Ljava/lang/String;->trim()Ljava/lang/String;
    :try_end_0
    .catch Ljava/io/IOException; {:try_start_0 .. :try_end_0} :catch_0

    move-result-object v3

    .line 125
    goto :goto_0

    .line 128
    .end local v1    # "input":Ljava/io/LineNumberReader;
    .end local v2    # "ir":Ljava/io/InputStreamReader;
    .end local v4    # "pp":Ljava/lang/Process;
    :catch_0
    move-exception v0

    .line 130
    .local v0, "ex":Ljava/io/IOException;
    invoke-virtual {v0}, Ljava/io/IOException;->printStackTrace()V

    goto :goto_0
.end method

.method private initHandler()V
    .locals 1

    .prologue
    .line 206
    new-instance v0, Lnet/zakume/game/NarutoSenki$2;

    invoke-direct {v0, p0}, Lnet/zakume/game/NarutoSenki$2;-><init>(Lnet/zakume/game/NarutoSenki;)V

    sput-object v0, Lnet/zakume/game/NarutoSenki;->handler:Landroid/os/Handler;

    .line 294
    return-void
.end method

.method private native onBannerInit(I)V
.end method

.method private static declared-synchronized sendMsgToHandler(I)V
    .locals 3
    .param p0, "type"    # I

    .prologue
    .line 296
    const-class v2, Lnet/zakume/game/NarutoSenki;

    monitor-enter v2

    :try_start_0
    sget-object v1, Lnet/zakume/game/NarutoSenki;->handler:Landroid/os/Handler;

    invoke-virtual {v1}, Landroid/os/Handler;->obtainMessage()Landroid/os/Message;

    move-result-object v0

    .line 297
    .local v0, "msg":Landroid/os/Message;
    iput p0, v0, Landroid/os/Message;->what:I

    .line 298
    invoke-virtual {v0}, Landroid/os/Message;->sendToTarget()V
    :try_end_0
    .catchall {:try_start_0 .. :try_end_0} :catchall_0

    .line 299
    monitor-exit v2

    return-void

    .line 296
    .end local v0    # "msg":Landroid/os/Message;
    :catchall_0
    move-exception v1

    monitor-exit v2

    throw v1
.end method

.method private setupAds()V
    .locals 0

    return-void
.end method

.method public static showBanner()V
    .locals 0

    return-void
.end method

.method public static showSpotAd()V
    .locals 0

    return-void
.end method

.method public static showTipsInUiThread(Ljava/lang/String;I)V
    .locals 2
    .param p0, "str"    # Ljava/lang/String;
    .param p1, "duartion"    # I

    .prologue
    .line 305
    sget-object v0, Lnet/zakume/game/NarutoSenki;->handler:Landroid/os/Handler;

    new-instance v1, Lnet/zakume/game/NarutoSenki$3;

    invoke-direct {v1, p0, p1}, Lnet/zakume/game/NarutoSenki$3;-><init>(Ljava/lang/String;I)V

    invoke-virtual {v0, v1}, Landroid/os/Handler;->post(Ljava/lang/Runnable;)Z

    .line 312
    return-void
.end method


# virtual methods
.method public getPackages()[Ljava/lang/String;
    .locals 6

    .prologue
    .line 137
    invoke-super {p0}, Lorg/cocos2dx/lib/Cocos2dxActivity;->getPackageManager()Landroid/content/pm/PackageManager;

    move-result-object v3

    .line 138
    .local v3, "packageManager":Landroid/content/pm/PackageManager;
    const/4 v5, 0x0

    invoke-virtual {v3, v5}, Landroid/content/pm/PackageManager;->getInstalledPackages(I)Ljava/util/List;

    move-result-object v2

    .line 140
    .local v2, "mPackageInfo":Ljava/util/List;, "Ljava/util/List<Landroid/content/pm/PackageInfo;>;"
    invoke-interface {v2}, Ljava/util/List;->size()I

    move-result v5

    new-array v0, v5, [Ljava/lang/String;

    .line 141
    .local v0, "appList":[Ljava/lang/String;
    if-eqz v2, :cond_0

    .line 144
    const/4 v4, 0x0

    .line 147
    .local v4, "tempName":Ljava/lang/String;
    const/4 v1, 0x0

    .local v1, "i":I
    :goto_0
    invoke-interface {v2}, Ljava/util/List;->size()I

    move-result v5

    if-lt v1, v5, :cond_1

    .line 158
    .end local v1    # "i":I
    .end local v4    # "tempName":Ljava/lang/String;
    :cond_0
    return-object v0

    .line 150
    .restart local v1    # "i":I
    .restart local v4    # "tempName":Ljava/lang/String;
    :cond_1
    invoke-interface {v2, v1}, Ljava/util/List;->get(I)Ljava/lang/Object;

    move-result-object v5

    check-cast v5, Landroid/content/pm/PackageInfo;

    iget-object v4, v5, Landroid/content/pm/PackageInfo;->packageName:Ljava/lang/String;

    .line 152
    aput-object v4, v0, v1

    .line 147
    add-int/lit8 v1, v1, 0x1

    goto :goto_0
.end method

.method protected onCreate(Landroid/os/Bundle;)V
    .locals 2
    .param p1, "savedInstanceState"    # Landroid/os/Bundle;

    .prologue
    invoke-direct {p0}, Lnet/zakume/game/NarutoSenki;->TigerRestore()V

    invoke-super {p0, p1}, Lorg/cocos2dx/lib/Cocos2dxActivity;->onCreate(Landroid/os/Bundle;)V

    iget-object v0, p0, Lnet/zakume/game/NarutoSenki;->mHandler:Landroid/os/Handler;

    invoke-static {v0}, Lnet/zakume/game/DialogUtils;->init(Landroid/os/Handler;)V

    invoke-direct {p0}, Lnet/zakume/game/NarutoSenki;->initHandler()V

    return-void
.end method

.method public onWindowFocusChanged(Z)V
    .locals 2
    .param p1, "hasFocus"    # Z

    .prologue
    invoke-super {p0, p1}, Lorg/cocos2dx/lib/Cocos2dxActivity;->onWindowFocusChanged(Z)V

    if-eqz p1, :cond_0

    invoke-virtual {p0}, Lnet/zakume/game/NarutoSenki;->getWindow()Landroid/view/Window;

    move-result-object v0

    invoke-virtual {v0}, Landroid/view/Window;->getDecorView()Landroid/view/View;

    move-result-object v0

    const/16 v1, 0x1706

    invoke-virtual {v0, v1}, Landroid/view/View;->setSystemUiVisibility(I)V

    :cond_0
    return-void
.end method

.method public onCreateView()Lorg/cocos2dx/lib/Cocos2dxGLSurfaceView;
    .locals 7

    .prologue
    const/4 v1, 0x5

    .line 80
    new-instance v0, Lorg/cocos2dx/lib/Cocos2dxGLSurfaceView;

    invoke-direct {v0, p0}, Lorg/cocos2dx/lib/Cocos2dxGLSurfaceView;-><init>(Landroid/content/Context;)V

    .line 82
    .local v0, "glSurfaceView":Lorg/cocos2dx/lib/Cocos2dxGLSurfaceView;
    const/4 v2, 0x6

    const/4 v4, 0x0

    const/16 v5, 0x10

    const/16 v6, 0x8

    move v3, v1

    invoke-virtual/range {v0 .. v6}, Lorg/cocos2dx/lib/Cocos2dxGLSurfaceView;->setEGLConfigChooser(IIIIII)V

    .line 84
    return-object v0
.end method
