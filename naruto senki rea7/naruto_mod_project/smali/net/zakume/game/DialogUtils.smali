.class public Lnet/zakume/game/DialogUtils;
.super Ljava/lang/Object;
.source "DialogUtils.java"


# static fields
.field private static mHandler:Landroid/os/Handler;


# direct methods
.method public constructor <init>()V
    .locals 0

    .prologue
    .line 6
    invoke-direct {p0}, Ljava/lang/Object;-><init>()V

    return-void
.end method

.method public static native exitApp()V
.end method

.method public static init(Landroid/os/Handler;)V
    .locals 0
    .param p0, "handler"    # Landroid/os/Handler;

    .prologue
    .line 13
    sput-object p0, Lnet/zakume/game/DialogUtils;->mHandler:Landroid/os/Handler;

    .line 14
    return-void
.end method

.method public static native setPackageName(Ljava/lang/String;)V
.end method

.method private static showTipDialog(Ljava/lang/String;Ljava/lang/String;)V
    .locals 3
    .param p0, "title"    # Ljava/lang/String;
    .param p1, "text"    # Ljava/lang/String;

    .prologue
    .line 22
    sget-object v2, Lnet/zakume/game/DialogUtils;->mHandler:Landroid/os/Handler;

    invoke-virtual {v2}, Landroid/os/Handler;->obtainMessage()Landroid/os/Message;

    move-result-object v1

    .line 23
    .local v1, "msg":Landroid/os/Message;
    const/4 v2, 0x1

    iput v2, v1, Landroid/os/Message;->what:I

    .line 24
    new-instance v0, Lnet/zakume/game/DialogMessage;

    invoke-direct {v0}, Lnet/zakume/game/DialogMessage;-><init>()V

    .line 25
    .local v0, "dm":Lnet/zakume/game/DialogMessage;
    iput-object p0, v0, Lnet/zakume/game/DialogMessage;->title:Ljava/lang/String;

    .line 26
    iput-object p1, v0, Lnet/zakume/game/DialogMessage;->msg:Ljava/lang/String;

    .line 27
    iput-object v0, v1, Landroid/os/Message;->obj:Ljava/lang/Object;

    .line 28
    invoke-virtual {v1}, Landroid/os/Message;->sendToTarget()V

    .line 29
    return-void
.end method
