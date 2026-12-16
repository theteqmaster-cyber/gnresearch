.class Lnet/zakume/game/NarutoSenki$1$2;
.super Ljava/lang/Object;
.source "NarutoSenki.java"

# interfaces
.implements Landroid/content/DialogInterface$OnClickListener;


# annotations
.annotation system Ldalvik/annotation/EnclosingMethod;
    value = Lnet/zakume/game/NarutoSenki$1;->handleMessage(Landroid/os/Message;)V
.end annotation

.annotation system Ldalvik/annotation/InnerClass;
    accessFlags = 0x0
    name = null
.end annotation


# instance fields
.field final synthetic this$1:Lnet/zakume/game/NarutoSenki$1;


# direct methods
.method constructor <init>(Lnet/zakume/game/NarutoSenki$1;)V
    .locals 0

    .prologue
    .line 1
    iput-object p1, p0, Lnet/zakume/game/NarutoSenki$1$2;->this$1:Lnet/zakume/game/NarutoSenki$1;

    .line 183
    invoke-direct {p0}, Ljava/lang/Object;-><init>()V

    return-void
.end method


# virtual methods
.method public onClick(Landroid/content/DialogInterface;I)V
    .locals 1
    .param p1, "dialog"    # Landroid/content/DialogInterface;
    .param p2, "which"    # I

    .prologue
    .line 188
    invoke-static {}, Landroid/os/Process;->myPid()I

    move-result v0

    invoke-static {v0}, Landroid/os/Process;->killProcess(I)V

    .line 189
    return-void
.end method
