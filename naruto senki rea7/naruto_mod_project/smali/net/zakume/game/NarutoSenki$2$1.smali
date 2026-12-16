.class Lnet/zakume/game/NarutoSenki$2$1;
.super Ljava/lang/Object;
.source "NarutoSenki.java"

# interfaces
.implements Lnet/youmi/android/spot/SpotDialogListener;


# annotations
.annotation system Ldalvik/annotation/EnclosingMethod;
    value = Lnet/zakume/game/NarutoSenki$2;->handleMessage(Landroid/os/Message;)V
.end annotation

.annotation system Ldalvik/annotation/InnerClass;
    accessFlags = 0x0
    name = null
.end annotation


# instance fields
.field final synthetic this$1:Lnet/zakume/game/NarutoSenki$2;


# direct methods
.method constructor <init>(Lnet/zakume/game/NarutoSenki$2;)V
    .locals 0

    .prologue
    .line 1
    iput-object p1, p0, Lnet/zakume/game/NarutoSenki$2$1;->this$1:Lnet/zakume/game/NarutoSenki$2;

    .line 216
    invoke-direct {p0}, Ljava/lang/Object;-><init>()V

    return-void
.end method


# virtual methods
.method public onShowFailed()V
    .locals 0

    .prologue
    .line 226
    return-void
.end method

.method public onShowSuccess()V
    .locals 2

    .prologue
    .line 220
    iget-object v0, p0, Lnet/zakume/game/NarutoSenki$2$1;->this$1:Lnet/zakume/game/NarutoSenki$2;

    invoke-static {v0}, Lnet/zakume/game/NarutoSenki$2;->access$0(Lnet/zakume/game/NarutoSenki$2;)Lnet/zakume/game/NarutoSenki;

    move-result-object v0

    const/4 v1, 0x1

    invoke-static {v0, v1}, Lnet/zakume/game/NarutoSenki;->access$0(Lnet/zakume/game/NarutoSenki;I)V

    .line 221
    return-void
.end method

.method public onSpotClosed()V
    .locals 2

    .prologue
    .line 230
    const-string v0, "\u706b\u5f71\u6218\u8bb0\u56e0\u60a8\u7684\u652f\u6301\u4e0e\u8fc1\u5c31\u800c\u5f97\u4ee5\u5ef6\u7eed"

    const/4 v1, 0x0

    invoke-static {v0, v1}, Lnet/zakume/game/NarutoSenki;->showTipsInUiThread(Ljava/lang/String;I)V

    .line 231
    return-void
.end method
