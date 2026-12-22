; ===========================================================================
; The envoy. Three classes, in the assembly language of forge/jvm.py:
;
;   duta/Main   what `java -jar` runs: the picture in a window
;   duta/Duta   a plugin for Bukkit, Spigot and Paper servers: /dasamuka
;   duta/Map    draws his face on a map
; ===========================================================================

class public duta/Main extends java/lang/Object

; static BufferedImage read(String name): a picture out of the archive
method public static read (Ljava/lang/String;)Ljava/awt/image/BufferedImage; stack 2 locals 1
    ldc duta/Main
    aload 0
    invokevirtual java/lang/Class getResource (Ljava/lang/String;)Ljava/net/URL;
    invokestatic javax/imageio/ImageIO read (Ljava/net/URL;)Ljava/awt/image/BufferedImage;
    areturn
end

method public static main ([Ljava/lang/String;)V stack 9 locals 3
    getstatic java/lang/System out Ljava/io/PrintStream;
    ldc "I am the eighth face, the envoy. My letter is on the door of the mountain: DHA."
    invokevirtual java/io/PrintStream println (Ljava/lang/String;)V
    getstatic java/lang/System out Ljava/io/PrintStream;
    ldc "I also go to Minecraft servers: put me in plugins/, then type /dasamuka."
    invokevirtual java/io/PrintStream println (Ljava/lang/String;)V
    invokestatic java/awt/GraphicsEnvironment isHeadless ()Z
    ifne done
    ; the jar is a picture as well, so read the jar as a picture
    new java/io/File
    dup
    ldc duta/Main
    invokevirtual java/lang/Class getProtectionDomain ()Ljava/security/ProtectionDomain;
    invokevirtual java/security/ProtectionDomain getCodeSource ()Ljava/security/CodeSource;
    invokevirtual java/security/CodeSource getLocation ()Ljava/net/URL;
    invokevirtual java/net/URL toURI ()Ljava/net/URI;
    invokespecial java/io/File <init> (Ljava/net/URI;)V
    invokestatic javax/imageio/ImageIO read (Ljava/io/File;)Ljava/awt/image/BufferedImage;
    astore 1
    aload 1
    ifnonnull whole
    ldc "map.png"
    invokestatic duta/Main read (Ljava/lang/String;)Ljava/awt/image/BufferedImage;
    astore 1
    goto show
  whole:
    ; a new door on the mountain
    aload 1
    invokevirtual java/awt/image/BufferedImage getGraphics ()Ljava/awt/Graphics;
    ldc "door.png"
    invokestatic duta/Main read (Ljava/lang/String;)Ljava/awt/image/BufferedImage;
    int DOOR_X
    int DOOR_Y
    aconst_null
    invokevirtual java/awt/Graphics drawImage (Ljava/awt/Image;IILjava/awt/image/ImageObserver;)Z
    pop
  show:
    new javax/swing/JFrame
    dup
    ldc "Dasamuka"
    invokespecial javax/swing/JFrame <init> (Ljava/lang/String;)V
    astore 2
    aload 2
    new javax/swing/JLabel
    dup
    new javax/swing/ImageIcon
    dup
    aload 1
    int 1200
    int -1
    int 4
    invokevirtual java/awt/image/BufferedImage getScaledInstance (III)Ljava/awt/Image;
    invokespecial javax/swing/ImageIcon <init> (Ljava/awt/Image;)V
    invokespecial javax/swing/JLabel <init> (Ljavax/swing/Icon;)V
    invokevirtual javax/swing/JFrame add (Ljava/awt/Component;)Ljava/awt/Component;
    pop
    aload 2
    int 3
    invokevirtual javax/swing/JFrame setDefaultCloseOperation (I)V
    aload 2
    invokevirtual javax/swing/JFrame pack ()V
    aload 2
    aconst_null
    invokevirtual javax/swing/JFrame setLocationRelativeTo (Ljava/awt/Component;)V
    aload 2
    int 1
    invokevirtual javax/swing/JFrame setVisible (Z)V
  done:
    return
end

; ---------------------------------------------------------------------------

; One map is enough for a server. Its number goes into config.yml, because a
; server that starts again still has the map, but has forgotten who draws it.

class public duta/Duta extends org/bukkit/plugin/java/JavaPlugin
field private map Lorg/bukkit/map/MapView;

method public <init> ()V stack 1 locals 1
    aload 0
    invokespecial org/bukkit/plugin/java/JavaPlugin <init> ()V
    return
end

; locals: 1 the map's number, 2 the map
method public onEnable ()V stack 3 locals 3
    aload 0
    invokevirtual duta/Duta getConfig ()Lorg/bukkit/configuration/file/FileConfiguration;
    ldc "map"
    int -1
    invokevirtual org/bukkit/configuration/file/FileConfiguration getInt (Ljava/lang/String;I)I
    istore 1
    iload 1
    iflt done
    iload 1
    invokestatic org/bukkit/Bukkit getMap (I)Lorg/bukkit/map/MapView;
    astore 2
    aload 2
    ifnull done
    aload 0
    aload 2
    invokespecial duta/Duta paint (Lorg/bukkit/map/MapView;)V
  done:
    return
end

; Take the landscape off a map, and put him on it. Locals: 1 map, 2 iterator
method private paint (Lorg/bukkit/map/MapView;)V stack 3 locals 3
    new java/util/ArrayList
    dup
    aload 1
    invokeinterface org/bukkit/map/MapView getRenderers ()Ljava/util/List;
    invokespecial java/util/ArrayList <init> (Ljava/util/Collection;)V
    invokevirtual java/util/ArrayList iterator ()Ljava/util/Iterator;
    astore 2
  next:
    aload 2
    invokeinterface java/util/Iterator hasNext ()Z
    ifeq bare
    aload 1
    aload 2
    invokeinterface java/util/Iterator next ()Ljava/lang/Object;
    checkcast org/bukkit/map/MapRenderer
    invokeinterface org/bukkit/map/MapView removeRenderer (Lorg/bukkit/map/MapRenderer;)Z
    pop
    goto next
  bare:
    aload 1
    new duta/Map
    dup
    invokespecial duta/Map <init> ()V
    invokeinterface org/bukkit/map/MapView addRenderer (Lorg/bukkit/map/MapRenderer;)V
    aload 0
    aload 1
    putfield duta/Duta map Lorg/bukkit/map/MapView;
    return
end

; locals: 1 sender, 2 command, 3 label, 4 arguments, 5 player, 6 item, 7 its meta
method public onCommand (Lorg/bukkit/command/CommandSender;Lorg/bukkit/command/Command;Ljava/lang/String;[Ljava/lang/String;)Z stack 6 locals 8
    aload 1
    instanceof org/bukkit/entity/Player
    ifne player
    aload 1
    ldc "He only shows himself to players. (His letter is DHA.)"
    invokeinterface org/bukkit/command/CommandSender sendMessage (Ljava/lang/String;)V
    int 1
    ireturn
  player:
    aload 1
    checkcast org/bukkit/entity/Player
    astore 5
    aload 0
    getfield duta/Duta map Lorg/bukkit/map/MapView;
    ifnonnull drawn
    aload 0
    aload 5
    invokeinterface org/bukkit/entity/Player getWorld ()Lorg/bukkit/World;
    invokestatic org/bukkit/Bukkit createMap (Lorg/bukkit/World;)Lorg/bukkit/map/MapView;
    invokespecial duta/Duta paint (Lorg/bukkit/map/MapView;)V
    aload 0
    invokevirtual duta/Duta getConfig ()Lorg/bukkit/configuration/file/FileConfiguration;
    ldc "map"
    aload 0
    getfield duta/Duta map Lorg/bukkit/map/MapView;
    invokeinterface org/bukkit/map/MapView getId ()I
    invokestatic java/lang/Integer valueOf (I)Ljava/lang/Integer;
    invokevirtual org/bukkit/configuration/file/FileConfiguration set (Ljava/lang/String;Ljava/lang/Object;)V
    aload 0
    invokevirtual duta/Duta saveConfig ()V
  drawn:
    ; an item that shows it
    new org/bukkit/inventory/ItemStack
    dup
    getstatic org/bukkit/Material FILLED_MAP Lorg/bukkit/Material;
    invokespecial org/bukkit/inventory/ItemStack <init> (Lorg/bukkit/Material;)V
    astore 6
    aload 6
    invokevirtual org/bukkit/inventory/ItemStack getItemMeta ()Lorg/bukkit/inventory/meta/ItemMeta;
    checkcast org/bukkit/inventory/meta/MapMeta
    astore 7
    aload 7
    aload 0
    getfield duta/Duta map Lorg/bukkit/map/MapView;
    invokeinterface org/bukkit/inventory/meta/MapMeta setMapView (Lorg/bukkit/map/MapView;)V
    aload 7
    ldc "Dasamuka"
    invokeinterface org/bukkit/inventory/meta/MapMeta setDisplayName (Ljava/lang/String;)V
    aload 6
    aload 7
    invokevirtual org/bukkit/inventory/ItemStack setItemMeta (Lorg/bukkit/inventory/meta/ItemMeta;)Z
    pop
    aload 5
    invokeinterface org/bukkit/entity/Player getInventory ()Lorg/bukkit/inventory/PlayerInventory;
    int 1
    anewarray org/bukkit/inventory/ItemStack
    dup
    int 0
    aload 6
    aastore
    invokeinterface org/bukkit/inventory/PlayerInventory addItem ([Lorg/bukkit/inventory/ItemStack;)Ljava/util/HashMap;
    invokevirtual java/util/HashMap isEmpty ()Z
    ifne taken
    ; both hands full: he lays it on the ground
    aload 5
    invokeinterface org/bukkit/entity/Player getWorld ()Lorg/bukkit/World;
    aload 5
    invokeinterface org/bukkit/entity/Player getLocation ()Lorg/bukkit/Location;
    aload 6
    invokeinterface org/bukkit/World dropItem (Lorg/bukkit/Location;Lorg/bukkit/inventory/ItemStack;)Lorg/bukkit/entity/Item;
    pop
  taken:
    aload 5
    ldc "At rest he shows one face. Hold the map and look at him; his letter is under his chin."
    invokeinterface org/bukkit/entity/Player sendMessage (Ljava/lang/String;)V
    int 1
    ireturn
end

; ---------------------------------------------------------------------------

class public duta/Map extends org/bukkit/map/MapRenderer
field private drawn Z

method public <init> ()V stack 1 locals 1
    aload 0
    invokespecial org/bukkit/map/MapRenderer <init> ()V
    return
end

method public render (Lorg/bukkit/map/MapView;Lorg/bukkit/map/MapCanvas;Lorg/bukkit/entity/Player;)V stack 4 locals 4
    aload 0
    getfield duta/Map drawn Z
    ifne done
    aload 2
    int 0
    int 0
    ldc "map.png"
    invokestatic duta/Main read (Ljava/lang/String;)Ljava/awt/image/BufferedImage;
    invokeinterface org/bukkit/map/MapCanvas drawImage (IILjava/awt/Image;)V
    aload 0
    int 1
    putfield duta/Map drawn Z
  done:
    return
end
