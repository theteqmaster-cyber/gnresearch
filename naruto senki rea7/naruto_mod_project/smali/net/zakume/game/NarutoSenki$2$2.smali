.class Lnet/zakume/game/NarutoSenki$2$2;
.super Ljava/lang/Object;
.source "NarutoSenki.java"

# interfaces
.implements Lnet/youmi/android/banner/AdViewListener;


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
    iput-object p1, p0, Lnet/zakume/game/NarutoSenki$2$2;->this$1:Lnet/zakume/game/NarutoSenki$2;

    .line 244
    invoke-direct {p0}, Ljava/lang/Object;-><init>()V

    return-void
.end method


# virtual methods
.method public onFailedToReceivedAd(Lnet/youmi/android/banner/AdView;)V
    .locals 2
    .param p1, "arg0"    # Lnet/youmi/android/banner/AdView;

    .prologue
    .line 258
    iget-object v0, p0, Lnet/zakume/game/NarutoSenki$2$2;->this$1:Lnet/zakume/game/NarutoSenki$2;

    invoke-static {v0}, Lnet/zakume/game/NarutoSenki$2;->access$0(Lnet/zakume/game/NarutoSenki$2;)Lnet/zakume/game/NarutoSenki;

    move-result-object v0

    const/4 v1, 0x0

    invoke-static {v0, v1}, Lnet/zakume/game/NarutoSenki;->access$0(Lnet/zakume/game/NarutoSenki;I)V

    .line 259
    return-void
.end method

.method public onReceivedAd(Lnet/youmi/android/banner/AdView;)V
    .locals 2
    .param p1, "arg0"    # Lnet/youmi/android/banner/AdView;

    .prologue
    .line 253
    iget-object v0, p0, Lnet/zakume/game/NarutoSenki$2$2;->this$1:Lnet/zakume/game/NarutoSenki$2;

    invoke-static {v0}, Lnet/zakume/game/NarutoSenki$2;->access$0(Lnet/zakume/game/NarutoSenki$2;)Lnet/zakume/game/NarutoSenki;

    move-result-object v0

    const/4 v1, 0x1

    invoke-static {v0, v1}, Lnet/zakume/game/NarutoSenki;->access$0(Lnet/zakume/game/NarutoSenki;I)V

    .line 254
    return-void
.end method

.method public onSwitchedAd(Lnet/youmi/android/banner/AdView;)V
    .locals 0
    .param p1, "arg0"    # Lnet/youmi/android/banner/AdView;

    .prologue
    .line 249
    return-void
.end method
