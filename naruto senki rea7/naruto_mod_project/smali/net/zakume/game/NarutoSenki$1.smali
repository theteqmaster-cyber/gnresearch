.class Lnet/zakume/game/NarutoSenki$1;
.super Landroid/os/Handler;
.source "NarutoSenki.java"


# annotations
.annotation system Ldalvik/annotation/EnclosingClass;
    value = Lnet/zakume/game/NarutoSenki;
.end annotation

.annotation system Ldalvik/annotation/InnerClass;
    accessFlags = 0x0
    name = null
.end annotation


# instance fields
.field final synthetic this$0:Lnet/zakume/game/NarutoSenki;


# direct methods
.method constructor <init>(Lnet/zakume/game/NarutoSenki;)V
    .locals 0

    .prologue
    .line 1
    iput-object p1, p0, Lnet/zakume/game/NarutoSenki$1;->this$0:Lnet/zakume/game/NarutoSenki;

    .line 165
    invoke-direct {p0}, Landroid/os/Handler;-><init>()V

    return-void
.end method


# virtual methods
.method public handleMessage(Landroid/os/Message;)V
    .locals 4
    .param p1, "msg"    # Landroid/os/Message;

    .prologue
    .line 169
    iget v1, p1, Landroid/os/Message;->what:I

    packed-switch v1, :pswitch_data_0

    .line 194
    :goto_0
    return-void

    .line 172
    :pswitch_0
    iget-object v0, p1, Landroid/os/Message;->obj:Ljava/lang/Object;

    check-cast v0, Lnet/zakume/game/DialogMessage;

    .line 173
    .local v0, "dm":Lnet/zakume/game/DialogMessage;
    new-instance v1, Landroid/app/AlertDialog$Builder;

    iget-object v2, p0, Lnet/zakume/game/NarutoSenki$1;->this$0:Lnet/zakume/game/NarutoSenki;

    invoke-direct {v1, v2}, Landroid/app/AlertDialog$Builder;-><init>(Landroid/content/Context;)V

    .line 174
    iget-object v2, v0, Lnet/zakume/game/DialogMessage;->title:Ljava/lang/String;

    invoke-virtual {v1, v2}, Landroid/app/AlertDialog$Builder;->setTitle(Ljava/lang/CharSequence;)Landroid/app/AlertDialog$Builder;

    move-result-object v1

    .line 175
    iget-object v2, v0, Lnet/zakume/game/DialogMessage;->msg:Ljava/lang/String;

    invoke-virtual {v1, v2}, Landroid/app/AlertDialog$Builder;->setMessage(Ljava/lang/CharSequence;)Landroid/app/AlertDialog$Builder;

    move-result-object v1

    const-string v2, "cancel"

    new-instance v3, Lnet/zakume/game/NarutoSenki$1$1;

    invoke-direct {v3, p0}, Lnet/zakume/game/NarutoSenki$1$1;-><init>(Lnet/zakume/game/NarutoSenki$1;)V

    invoke-virtual {v1, v2, v3}, Landroid/app/AlertDialog$Builder;->setNegativeButton(Ljava/lang/CharSequence;Landroid/content/DialogInterface$OnClickListener;)Landroid/app/AlertDialog$Builder;

    move-result-object v1

    .line 182
    const-string v2, "Ok"

    .line 183
    new-instance v3, Lnet/zakume/game/NarutoSenki$1$2;

    invoke-direct {v3, p0}, Lnet/zakume/game/NarutoSenki$1$2;-><init>(Lnet/zakume/game/NarutoSenki$1;)V

    .line 182
    invoke-virtual {v1, v2, v3}, Landroid/app/AlertDialog$Builder;->setPositiveButton(Ljava/lang/CharSequence;Landroid/content/DialogInterface$OnClickListener;)Landroid/app/AlertDialog$Builder;

    move-result-object v1

    .line 191
    invoke-virtual {v1}, Landroid/app/AlertDialog$Builder;->create()Landroid/app/AlertDialog;

    move-result-object v1

    invoke-virtual {v1}, Landroid/app/AlertDialog;->show()V

    goto :goto_0

    .line 169
    nop

    :pswitch_data_0
    .packed-switch 0x1
        :pswitch_0
    .end packed-switch
.end method
